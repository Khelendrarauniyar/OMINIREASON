from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def _run_command(cmd: list[str]) -> tuple[bool, str]:
    try:
        completed = subprocess.run(cmd, capture_output=True, text=True, check=False)
        ok = completed.returncode == 0
        output = (completed.stdout or "") + (completed.stderr or "")
        return ok, output.strip()
    except Exception as exc:
        return False, str(exc)


def _check_env(keys: list[str]) -> list[dict]:
    checks: list[dict] = []
    for key in keys:
        value = os.getenv(key, "")
        checks.append(
            {
                "name": f"env:{key}",
                "ok": bool(value.strip()),
                "detail": "set" if value.strip() else "missing",
            }
        )
    return checks


def _check_files(paths: list[Path]) -> list[dict]:
    checks: list[dict] = []
    for path in paths:
        exists = path.exists()
        checks.append(
            {
                "name": f"file:{path.as_posix()}",
                "ok": exists,
                "detail": "exists" if exists else "missing",
            }
        )
    return checks


def _check_compose(files: list[Path]) -> list[dict]:
    checks: list[dict] = []
    for compose_file in files:
        ok, output = _run_command(["docker", "compose", "-f", str(compose_file), "config", "--quiet"])
        checks.append(
            {
                "name": f"compose:{compose_file.as_posix()}",
                "ok": ok,
                "detail": output[:800] if output else "ok",
            }
        )
    return checks


def _to_markdown(report: dict) -> str:
    lines = [
        "# Staging Preflight Report",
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
    parser = argparse.ArgumentParser(description="Run hosted-staging preflight checks")
    parser.add_argument("--out-json", required=True)
    parser.add_argument("--out-md", required=True)
    parser.add_argument("--warn-only", action="store_true", help="Always exit 0 even when checks fail")
    args = parser.parse_args()

    workspace = Path(__file__).resolve().parents[1]

    env_checks = _check_env(
        [
            "STAGING_HOST",
            "STAGING_USER",
            "STAGING_SSH_KEY",
            "OMNI_GENERATOR_ENDPOINT",
            "OMNI_GENERATOR_API_KEY",
            "OMNI_GENERATOR_MODEL",
            "OMNI_RERANKER_ENDPOINT",
            "OMNI_RERANKER_API_KEY",
            "OMNI_RERANKER_MODEL",
            "OMNI_API_AUTH_KEY",
        ]
    )

    file_checks = _check_files(
        [
            workspace / ".github/workflows/ci-cd.yml",
            workspace / "deploy/staging/docker-compose.staging.yml",
            workspace / "deploy/staging/rollback.ps1",
            workspace / "observability/docker-compose.observability.yml",
            workspace / "observability/alerts/omni_rules.yml",
            workspace / "observability/dashboards/gate_d_dashboard.json",
            workspace / "reports/scaled_evaluation_report.json",
        ]
    )

    compose_checks = _check_compose(
        [
            workspace / "deploy/staging/docker-compose.staging.yml",
            workspace / "observability/docker-compose.observability.yml",
        ]
    )

    checks = env_checks + file_checks + compose_checks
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

    print(f"Preflight complete pass={report['pass']} failed={report['failed_count']}")
    if failed and not args.warn_only:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
