from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.models.schema import DocumentRecord
from backend.retrieval.chunking import chunk_text


def main() -> None:
    parser = argparse.ArgumentParser(description="Chunk normalized records into retrieval chunks")
    parser.add_argument("--input", required=True, help="Path to normalized JSONL records")
    parser.add_argument("--output", required=True, help="Path to output chunks JSONL")
    parser.add_argument("--chunk-size", type=int, default=500)
    parser.add_argument("--overlap", type=int, default=100)
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    written = 0
    with input_path.open("r", encoding="utf-8") as src, output_path.open(
        "w", encoding="utf-8"
    ) as dst:
        for line in src:
            if not line.strip():
                continue
            record = DocumentRecord.model_validate_json(line)
            chunks = chunk_text(
                record.text,
                base_chunk_id=record.doc_id,
                chunk_size=args.chunk_size,
                overlap=args.overlap,
            )
            for chunk in chunks:
                payload = {
                    "doc_id": record.doc_id,
                    "chunk_id": chunk.chunk_id,
                    "text": chunk.text,
                    "source": record.source,
                    "modality": record.modality,
                    "language": record.language,
                    "metadata": {
                        **record.metadata.model_dump(mode="json"),
                        "start_token": chunk.start_token,
                        "end_token": chunk.end_token,
                    },
                }
                dst.write(json.dumps(payload, ensure_ascii=True) + "\n")
                written += 1

    print(f"Chunked records written={written}")


if __name__ == "__main__":
    main()
