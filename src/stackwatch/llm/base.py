"""Abstract LLM provider (OpenAI-compatible chat, etc.)."""

from __future__ import annotations

from abc import ABC, abstractmethod

from pydantic import BaseModel, Field


class LLMResponse(BaseModel):
    model_config = {"extra": "forbid"}

    text: str
    model: str = ""
    raw: dict[str, object] = Field(default_factory=dict)


class LLMProvider(ABC):
    """Call a chat/completions-style API."""

    plugin_id: str

    @abstractmethod
    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        """Return assistant text for the given OpenAI-style messages."""
