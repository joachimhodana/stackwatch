"""Pipeline runner tests."""

from __future__ import annotations

import httpx
import pytest

import stackwatch.plugins  # noqa: F401
from stackwatch.config.schema import LLMSettings, PipelineSettings, StackwatchConfig, StepEntry
from stackwatch.core.registry import register_step
from stackwatch.models.events import ScrapedItem
from stackwatch.pipeline.base import PipelineItem, Step
from stackwatch.pipeline.context import PipelineContext
from stackwatch.pipeline.runner import run_pipeline


@pytest.mark.asyncio
async def test_run_pipeline_noop_step() -> None:
    @register_step("noop")
    class NoopStep(Step):
        async def run(
            self,
            items: list[PipelineItem],
            context: PipelineContext,
            step_config: dict[str, object],
        ) -> list[PipelineItem]:
            _ = context, step_config
            return list(items)

    cfg = StackwatchConfig(
        llm=LLMSettings(provider="openai", api_key="dummy", default_model="gpt-4o-mini"),
        sources=[],
        pipeline=PipelineSettings(
            steps=[StepEntry(id="noop", enabled=True, config={})],
        ),
        notifications=[],
    )
    async with httpx.AsyncClient() as client:
        ctx = PipelineContext(config=cfg, http_client=client, llm=None)
        items = [
            ScrapedItem(id="1", source_id="s", title="t", url="https://example.com", text="hello"),
        ]
        out = await run_pipeline(items, ctx)
    assert len(out) == 1
    assert out[0].text == "hello"
