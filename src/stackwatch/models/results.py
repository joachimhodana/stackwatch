"""Run / orchestration result models."""

from __future__ import annotations

from pydantic import BaseModel, Field

from stackwatch.models.events import ScrapedItem, TransformedItem


class RunResult(BaseModel):
    """Outcome of a full scrape → pipeline cycle."""

    model_config = {"extra": "forbid"}

    items: list[ScrapedItem | TransformedItem] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
