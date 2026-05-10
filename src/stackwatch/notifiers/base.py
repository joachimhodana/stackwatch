"""Abstract notification channel."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from stackwatch.models.results import RunResult


class Notifier(ABC):
    """Send a run result to an external channel."""

    plugin_id: str

    @abstractmethod
    async def notify(self, run_result: RunResult, config: dict[str, Any]) -> None:
        """Deliver notification according to notifier-specific config."""
