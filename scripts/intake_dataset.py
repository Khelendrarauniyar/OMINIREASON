from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.models.schema import DocumentRecord


def _iter_jsonl(path: Path) -> Iterable[dict]:
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                yield json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSONL at line {line_no}: {exc}") from exc


def _iter_json(path: Path) -> Iterable[dict]:
    with path.open("r", encoding="utf-8") as handle:
        loaded = json.load(handle)

    if isinstance(loaded, list):
        for item in loaded:
            if isinstance(item, dict):
                yield item
        return

    if isinstance(loaded, dict):
        # Accept a single record for quick local tests.
        yield loaded
        return

    raise ValueError("JSON input must be an object or array of objects")


def _normalize_record(raw: dict) -> DocumentRecord:
    now_iso = datetime.now(timezone.utc).isoformat()
    payload = {
        "doc_id": raw.get("doc_id") or raw.get("id") or "",
        "chunk_id": raw.get("chunk_id") or raw.get("id") or "",
        "text": raw.get("text", ""),
        "source": raw.get("source", "unknown"),
        "modality": raw.get("modality", "text"),
        "language": raw.get("language", "en"),
        "created_at": raw.get("created_at", now_iso),
        "metadata": raw.get("metadata", {}),
    }
    return DocumentRecord(**payload)


def intake(input_path: Path, output_path: Path) -> tuple[int, int]:
    if input_path.suffix.lower() == ".jsonl":
        items = _iter_jsonl(input_path)
    elif input_path.suffix.lower() == ".json":
        items = _iter_json(input_path)
    else:
        raise ValueError("Supported input formats are .json and .jsonl")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    accepted = 0
    rejected = 0

    with output_path.open("w", encoding="utf-8") as out:
        for raw in items:
            try:
                record = _normalize_record(raw)
                out.write(json.dumps(record.to_json_dict(), ensure_ascii=True) + "\n")
                accepted += 1
            except Exception:
                rejected += 1

    return accepted, rejected


def main() -> None:
    parser = argparse.ArgumentParser(description="Normalize dataset records into Omni-RAG schema")
    parser.add_argument("--input", required=True, help="Path to input .json or .jsonl")
    parser.add_argument("--output", required=True, help="Path to output normalized .jsonl")
    args = parser.parse_args()

    accepted, rejected = intake(Path(args.input), Path(args.output))
    print(f"Accepted={accepted} Rejected={rejected}")


if __name__ == "__main__":
    main()
