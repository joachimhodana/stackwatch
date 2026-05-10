"""OpenAI-compatible Chat Completions (works for OpenAI, Groq, and similar hosts)."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from stackwatch.core.registry import register_llm_provider
from stackwatch.llm.base import LLMProvider, LLMResponse

logger = logging.getLogger(__name__)


@register_llm_provider("openai")
class OpenAICompatProvider(LLMProvider):
    """POST ``{base_url}/chat/completions`` with Bearer auth."""

    default_base_url: str = "https://api.openai.com/v1"

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str | None,
        default_model: str | None,
        client: httpx.AsyncClient,
    ) -> None:
        raw_base = (base_url or self.default_base_url).strip()
        self._base_url = raw_base.rstrip("/")
        self._api_key = api_key
        self._default_model = default_model
        self._client = client

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        resolved = model or self._default_model or "gpt-4o-mini"
        url = f"{self._base_url}/chat/completions"
        payload: dict[str, Any] = {
            "model": resolved,
            "messages": messages,
        }
        if temperature is not None:
            payload["temperature"] = temperature
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens

        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        logger.debug("LLM request model=%s url=%s", resolved, url)
        resp = await self._client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
        try:
            choice0 = data["choices"][0]
            msg = choice0["message"]
            text = str(msg.get("content") or "")
        except (KeyError, IndexError, TypeError) as e:
            raise RuntimeError(f"Unexpected LLM response shape: {data!r}") from e
        return LLMResponse(text=text, model=str(data.get("model") or resolved), raw=data)
