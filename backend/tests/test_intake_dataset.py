from __future__ import annotations

import json
from pathlib import Path

from scripts.intake_dataset import intake


def test_intake_accepts_valid_jsonl(tmp_path: Path) -> None:
    input_path = tmp_path / "in.jsonl"
    output_path = tmp_path / "out.jsonl"
    input_path.write_text(
        json.dumps(
            {
                "id": "doc_1",
                "text": "Water evaporates at the surface.",
                "source": "ScienceQA",
                "modality": "text",
                "language": "en",
            }
        )
        + "\n",
        encoding="utf-8",
    )

    accepted, rejected = intake(input_path, output_path)
    lines = output_path.read_text(encoding="utf-8").splitlines()

    assert accepted == 1
    assert rejected == 0
    assert len(lines) == 1


def test_intake_rejects_invalid_records(tmp_path: Path) -> None:
    input_path = tmp_path / "in.jsonl"
    output_path = tmp_path / "out.jsonl"
    input_path.write_text(json.dumps({"id": "doc_2", "text": ""}) + "\n", encoding="utf-8")

    accepted, rejected = intake(input_path, output_path)

    assert accepted == 0
    assert rejected == 1
