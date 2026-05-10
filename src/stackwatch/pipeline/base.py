"""Abstract pipeline step."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

from stackwatch.models.events import ScrapedItem, TransformedItem

if TYPE_CHECKING:
    from stackwatch.pipeline.context import PipelineContext

PipelineItem = ScrapedItem | TransformedItem


class Step(ABC):
    """Transform a stream of items (scraped or from prior steps)."""

    plugin_id: str

    @abstractmethod
    async def run(
        self,
        items: list[PipelineItem],
        context: PipelineContext,
        step_config: dict[str, Any],
    ) -> list[PipelineItem]:
        """Return the next iteration of items (may replace or reduce the list)."""
