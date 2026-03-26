from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class Metadata(BaseModel):
    topic: str | None = None
    license: str | None = None

    model_config = ConfigDict(extra="allow")


class DocumentRecord(BaseModel):
    doc_id: str = Field(min_length=1)
    chunk_id: str = Field(min_length=1)
    text: str = Field(min_length=1)
    source: str = Field(min_length=1)
    modality: str = Field(min_length=1)
    language: str = Field(min_length=2)
    created_at: datetime
    metadata: Metadata = Field(default_factory=Metadata)

    model_config = ConfigDict(extra="allow")

    def to_json_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
