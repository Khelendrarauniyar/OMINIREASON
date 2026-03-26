from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import httpx


def _check_health(client: httpx.Client) -> dict:
    try:
        response = client.get("/health")
        ok = response.status_code == 200
        detail = f"status={response.status_code}"
        return {"name": "health", "ok": ok, "detail": detail}
    except Exception as exc:
        return {"name": "health", "ok": False, "detail": str(exc)}


def _check_metrics(client: httpx.Client, headers: dict[str, str]) -> dict:
    try:
        response = client.get("/metrics", headers=headers)
        ok = response.status_code == 200 and "omni_query_requests_total" in response.text
        detail = f"status={response.status_code}"
        return {"name": "metrics", "ok": ok, "detail": detail}
    except Exception as exc:
        return {"name": "metrics", "ok": False, "detail": str(exc)}


def _check_query(client: httpx.Client, headers: dict[str, str]) -> dict:
    payload = {
        "question": "What causes evaporation at the liquid surface?",
        "evidence": [
            {
                "id": "E1",
                "text": "Evaporation happens when molecules at a liquid surface gain enough energy to escape into vapor.",
                "source": "ScienceQA",
                "score": 0.91,
            }
        ],
    }
    try:
        response = client.post("/query", headers=headers, json=payload)
        body = response.json() if response.headers.get("content-type", "").startswith("application/json") else {}
        ok = response.status_code == 200 and isinstance(body, dict) and "trace" in body
        detail = f"status={response.status_code}"
        return {"name": "query", "ok": ok, "detail": detail}
    except Exception as exc:
        return {"name": "query", "ok": False, "detail": str(exc)}


def _to_markdown(report: dict) -> str:
    lines = [
        "# Staging Smoke Report",
        "",
        f"- Generated at: {report['generated_at_utc']}",
        f"- Base URL: {report['base_url']}",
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
    parser = argparse.ArgumentParser(description="Run staging smoke tests against deployed API")
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--api-key", default="")
    parser.add_argument("--out-json", required=True)
    parser.add_argument("--out-md", required=True)
    parser.add_argument("--timeout-seconds", type=float, default=10.0)
    parser.add_argument("--warn-only", action="store_true")
    args = parser.parse_args()

    headers: dict[str, str] = {}
    if args.api_key.strip():
        headers["x-api-key"] = args.api_key.strip()

    with httpx.Client(base_url=args.base_url.rstrip("/"), timeout=args.timeout_seconds) as client:
        checks = [
            _check_health(client),
            _check_metrics(client, headers),
            _check_query(client, headers),
        ]

    failed = [c for c in checks if not c["ok"]]
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "base_url": args.base_url.rstrip("/"),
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

    print(f"Smoke complete pass={report['pass']} failed={report['failed_count']}")
    if failed and not args.warn_only:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
