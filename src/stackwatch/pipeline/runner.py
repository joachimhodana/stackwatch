"""Execute configured pipeline steps in order."""

from __future__ import annotations

import logging

from stackwatch.core.registry import get_step_class
from stackwatch.models.events import ScrapedItem
from stackwatch.pipeline.base import PipelineItem, Step
from stackwatch.pipeline.context import PipelineContext

logger = logging.getLogger(__name__)


async def run_pipeline(
    items: list[ScrapedItem],
    context: PipelineContext,
) -> list[PipelineItem]:
    """Run enabled steps from config in order."""
    current: list[PipelineItem] = list(items)
    for step_entry in context.config.pipeline.steps:
        if not step_entry.enabled:
            continue
        step_cls: type[Step] = get_step_class(step_entry.id)
        step = step_cls()
        logger.info("Running pipeline step %s", step_entry.id)
        current = await step.run(current, context, step_entry.config)
    return current
