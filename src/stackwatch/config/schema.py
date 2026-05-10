"""Pydantic models for root `config.yml`."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class LLMSettings(BaseModel):
    model_config = {"extra": "forbid"}

    provider: str = Field(..., description="Registered LLM provider id (e.g. groq, openai).")
    api_key: str = ""
    base_url: str | None = None
    default_model: str | None = None


class SourceEntry(BaseModel):
    model_config = {"extra": "forbid"}

    id: str = Field(..., description="Registered scraper plugin id (e.g. python_docs).")
    source_id: str | None = Field(
        default=None,
        description="Logical label for scraped items; defaults to '{id}-{index}'.",
    )
    enabled: bool = True


class StepEntry(BaseModel):
    model_config = {"extra": "forbid"}

    id: str
    enabled: bool = True
    config: dict[str, Any] = Field(default_factory=dict)


class PipelineSettings(BaseModel):
    model_config = {"extra": "forbid"}

    steps: list[StepEntry] = Field(default_factory=list)


class NotificationEntry(BaseModel):
    model_config = {"extra": "forbid"}

    id: str
    enabled: bool = True
    config: dict[str, Any] = Field(default_factory=dict)


class StackwatchConfig(BaseModel):
    model_config = {"extra": "forbid"}

    llm: LLMSettings
    sources: list[SourceEntry] = Field(default_factory=list)
    pipeline: PipelineSettings = Field(default_factory=PipelineSettings)
    notifications: list[NotificationEntry] = Field(default_factory=list)
