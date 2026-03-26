from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path


def _load_dotenv(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        values[key] = value
    return values


def _status(name: str, ok: bool, detail: str) -> dict[str, str | bool]:
    return {"name": name, "ok": ok, "detail": detail}


def _check_package_vllm() -> dict[str, str | bool]:
    try:
        import vllm  # noqa: F401

        return _status("vllm_installed", True, "vllm import succeeded")
    except Exception as exc:
        return _status("vllm_installed", False, f"vllm not importable: {exc}")


def _check_model_dir(model_dir: Path, min_safetensors: int) -> list[dict[str, str | bool]]:
    checks: list[dict[str, str | bool]] = []

    exists = model_dir.exists()
    checks.append(_status("model_dir_exists", exists, f"path={model_dir}"))
    if not exists:
        return checks

    config_exists = (model_dir / "config.json").exists()
    checks.append(_status("model_config_exists", config_exists, f"config.json={config_exists}"))

    shards = list(model_dir.glob("*.safetensors"))
    shard_count = len(shards)
    checks.append(
        _status(
            "model_shard_count",
            shard_count >= min_safetensors,
            f"found={shard_count}, required>={min_safetensors}",
        )
    )

    total_bytes = sum(p.stat().st_size for p in model_dir.rglob("*") if p.is_file())
    checks.append(
        _status(
            "model_size_nonzero",
            total_bytes > 0,
            f"size_gb={total_bytes / (1024**3):.2f}",
        )
    )

    return checks


def _get_setting(dotenv: dict[str, str], key: str) -> str | None:
    env_value = os.getenv(key)
    if env_value is not None and env_value != "":
        return env_value
    return dotenv.get(key)


def _check_env(dotenv: dict[str, str], expected_model: str) -> list[dict[str, str | bool]]:
    checks: list[dict[str, str | bool]] = []

    runtime = _get_setting(dotenv, "OMNI_GENERATOR_RUNTIME")
    endpoint = _get_setting(dotenv, "OMNI_GENERATOR_ENDPOINT")
    model = _get_setting(dotenv, "OMNI_GENERATOR_MODEL")
    qdrant_url = _get_setting(dotenv, "OMNI_QDRANT_URL")

    checks.append(
        _status(
            "env_generator_runtime",
            runtime == "openai-compatible",
            f"value={runtime!r}, expected='openai-compatible'",
        )
    )
    checks.append(
        _status(
            "env_generator_endpoint",
            bool(endpoint),
            f"value={endpoint!r}",
        )
    )
    checks.append(
        _status(
            "env_generator_model",
            model == expected_model,
            f"value={model!r}, expected={expected_model!r}",
        )
    )
    checks.append(
        _status(
            "env_qdrant_url",
            bool(qdrant_url),
            f"value={qdrant_url!r}",
        )
    )

    old_var = _get_setting(dotenv, "OMNI_QUADRANT_ENDPOINT")
    checks.append(
        _status(
            "env_old_qdrant_var_not_used",
            old_var is None,
            "Use OMNI_QDRANT_URL instead of OMNI_QUADRANT_ENDPOINT",
        )
    )

    return checks


def _check_vllm_endpoint(url: str, timeout_seconds: float) -> dict[str, str | bool]:
    try:
        import httpx

        with httpx.Client(timeout=timeout_seconds) as client:
            response = client.get(url.rstrip("/") + "/v1/models")
            ok = response.status_code == 200
            return _status("vllm_models_endpoint", ok, f"status={response.status_code}")
    except Exception as exc:
        return _status("vllm_models_endpoint", False, str(exc))


def _to_markdown(report: dict) -> str:
    lines = [
        "# Local Model Runtime Preflight",
        "",
        f"- Generated at: {report['generated_at_utc']}",
        f"- Pass: {report['pass']}",
        f"- Failed checks: {report['failed_count']}",
        "",
        "## Checks",
    ]
    for check in report["checks"]:
        status = "PASS" if check["ok"] else "FAIL"
        lines.append(f"- [{status}] {check['name']} -> {check['detail']}")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate local Qwen model runtime readiness")
    parser.add_argument(
        "--model-dir",
        default="data/models/Qwen3-Omni-30B-A3B-Instruct",
        help="Path to local model directory",
    )
    parser.add_argument(
        "--expected-model",
        default="Qwen/Qwen3-Omni-30B-A3B-Instruct",
        help="Expected OMNI_GENERATOR_MODEL value",
    )
    parser.add_argument("--dotenv", default=".env", help="Path to .env file")
    parser.add_argument("--vllm-url", default="http://127.0.0.1:8001", help="vLLM base URL")
    parser.add_argument("--timeout-seconds", type=float, default=5.0)
    parser.add_argument("--min-safetensors", type=int, default=16)
    parser.add_argument("--out-json", default="reports/local_model_preflight.json")
    parser.add_argument("--out-md", default="reports/local_model_preflight.md")
    parser.add_argument("--warn-only", action="store_true")
    args = parser.parse_args()

    dotenv_values = _load_dotenv(Path(args.dotenv))

    checks: list[dict[str, str | bool]] = []
    checks.append(_check_package_vllm())
    checks.extend(_check_model_dir(Path(args.model_dir), args.min_safetensors))
    checks.extend(_check_env(dotenv_values, args.expected_model))
    checks.append(_check_vllm_endpoint(args.vllm_url, args.timeout_seconds))

    failed = [c for c in checks if not c["ok"]]
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "pass": len(failed) == 0,
        "failed_count": len(failed),
        "checks": checks,
    }

    out_json = Path(args.out_json)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, ensure_ascii=True, indent=2), encoding="utf-8")

    out_md = Path(args.out_md)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(_to_markdown(report), encoding="utf-8")

    print(f"Local model preflight pass={report['pass']} failed={report['failed_count']}")
    if failed and not args.warn_only:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
