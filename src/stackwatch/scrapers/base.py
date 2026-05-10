"""Abstract scraper (watcher)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from stackwatch.models.events import ScrapedItem


class Scraper(ABC):
    """Fetch and normalize content for a configured source."""

    plugin_id: str

    @abstractmethod
    async def scrape(self, source_id: str, config: dict[str, Any]) -> list[ScrapedItem]:
        """Return one or more items for this source."""
