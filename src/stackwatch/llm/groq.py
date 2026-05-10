"""Groq exposes an OpenAI-compatible API."""

from __future__ import annotations

import httpx

from stackwatch.core.registry import register_llm_provider
from stackwatch.llm.openai_compat import OpenAICompatProvider


@register_llm_provider("groq")
class GroqProvider(OpenAICompatProvider):
    default_base_url: str = "https://api.groq.com/openai/v1"

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str | None,
        default_model: str | None,
        client: httpx.AsyncClient,
    ) -> None:
        super().__init__(
            api_key=api_key,
            base_url=base_url,
            default_model=default_model,
            client=client,
        )
