"""Shared context for pipeline steps."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import httpx

if TYPE_CHECKING:
    from stackwatch.config.schema import StackwatchConfig
    from stackwatch.llm.base import LLMProvider


@dataclass
class PipelineContext:
    """Runtime dependencies available to every `Step`."""

    config: StackwatchConfig
    http_client: httpx.AsyncClient
    llm: LLMProvider | None = None
