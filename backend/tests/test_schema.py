from __future__ import annotations

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from backend.models.schema import DocumentRecord


def test_document_record_accepts_valid_payload() -> None:
    record = DocumentRecord(
        doc_id="src_001",
        chunk_id="src_001_c01",
        text="Evaporation is a phase transition.",
        source="ScienceQA",
        modality="text",
        language="en",
        created_at=datetime.now(timezone.utc),
        metadata={"topic": "physics", "license": "cc-by-4.0"},
    )

    payload = record.to_json_dict()
    assert payload["doc_id"] == "src_001"
    assert payload["metadata"]["topic"] == "physics"


def test_document_record_rejects_empty_required_fields() -> None:
    with pytest.raises(ValidationError):
        DocumentRecord(
            doc_id="",
            chunk_id="src_001_c01",
            text="x",
            source="ScienceQA",
            modality="text",
            language="en",
            created_at=datetime.now(timezone.utc),
        )
