"""Models for scraped and transformed content."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ScrapedItem(BaseModel):
    """One unit of scraped content (e.g. a page or section)."""

    model_config = {"extra": "forbid"}

    id: str = Field(..., description="Stable id within a run (e.g. slug or hash).")
    source_id: str = Field(..., description="Configured source id from config.yml.")
    title: str = ""
    url: str = ""
    text: str = Field(default="", description="Plain text or markdown body.")
    metadata: dict[str, Any] = Field(default_factory=dict)


class TransformedItem(BaseModel):
    """Output of a pipeline step (can replace or augment scraped items)."""

    model_config = {"extra": "forbid"}

    id: str
    source_id: str
    title: str = ""
    url: str = ""
    text: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
    step_id: str = Field(default="", description="Last step that produced this item.")
