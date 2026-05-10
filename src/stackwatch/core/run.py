"""Orchestrate scrape → pipeline → notifications."""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path
from typing import cast

import httpx

import stackwatch.plugins  # noqa: F401
from stackwatch.config.loader import load_config
from stackwatch.core.logging import setup_logging
from stackwatch.core.registry import get_llm_provider_class, get_notifier_class, get_scraper_class
from stackwatch.core.state import StateStore, get_state_db_path
from stackwatch.llm.base import LLMProvider
from stackwatch.models.events import ScrapedItem
from stackwatch.models.results import RunResult
from stackwatch.pipeline.base import PipelineItem
from stackwatch.pipeline.context import PipelineContext
from stackwatch.pipeline.runner import run_pipeline

logger = logging.getLogger(__name__)


async def run_once(config_path: Path, *, force: bool = False) -> RunResult:
    """Load config, scrape sources, run pipeline, notify."""
    setup_logging()
    config = load_config(config_path)
    errors: list[str] = []
    scraped: list[ScrapedItem] = []

    store = StateStore(get_state_db_path())

    async with httpx.AsyncClient(follow_redirects=True, timeout=60.0) as client:
        llm = None
        needs_llm = any(s.enabled and s.id == "summarize" for s in config.pipeline.steps)
        if needs_llm and config.llm.provider:
            try:
                cls = get_llm_provider_class(config.llm.provider)
                factory = cast(Callable[..., LLMProvider], cls)
                llm = factory(
                    api_key=config.llm.api_key,
                    base_url=config.llm.base_url,
                    default_model=config.llm.default_model,
                    client=client,
                )
            except Exception as e:
                errors.append(f"llm ({config.llm.provider}): {e}")
                logger.exception("LLM init failed")

        ctx = PipelineContext(config=config, http_client=client, llm=llm)

        for idx, src in enumerate(config.sources):
            if not src.enabled:
                continue
            logical_id = src.source_id or f"{src.id}-{idx}"
            try:
                scraper_cls = get_scraper_class(src.id)
                scraper = scraper_cls()
                items = await scraper.scrape(logical_id, {})
                scraped.extend(items)
            except Exception as e:
                errors.append(f"source {logical_id}: {e}")
                logger.exception("Scraper failed for %s", logical_id)

        if not force:
            # Special-case gating: if python_prerelease hasn't advanced, do nothing.
            for it in scraped:
                if it.source_id.startswith("python_prerelease"):
                    target_version = str(it.metadata.get("target_version") or "")
                    if target_version:
                        last_notified = store.get("python_prerelease_last_notified", "")
                        if target_version == last_notified:
                            logger.info(
                                "python_prerelease still %s; skipping pipeline+notifications.",
                                target_version,
                            )
                            return RunResult(items=[], errors=list(errors))

        try:
            final_items: list[PipelineItem] = await run_pipeline(scraped, ctx)
        except Exception as e:
            errors.append(f"pipeline: {e}")
            logger.exception("Pipeline failed")
            # Never fall back to sending raw scraped content to notifiers.
            final_items = []

    # De-dup: only notify when output fingerprint changes.
    import hashlib

    joined_parts: list[str] = []
    for out_it in final_items:
        src_id = getattr(out_it, "source_id", "")
        item_id = getattr(out_it, "id", "")
        url = getattr(out_it, "url", "")
        text = (getattr(out_it, "text", "") or "")[:5000]
        joined_parts.append(f"{src_id}|{item_id}|{url}|{text}")
    joined = "\n".join(joined_parts)
    fingerprint = hashlib.sha256(joined.encode("utf-8")).hexdigest()
    last_fp = store.get("last_fingerprint", "")

    result = RunResult(items=final_items, errors=list(errors))

    if not force:
        if fingerprint == last_fp and not result.errors:
            logger.info("No changes since last run; skipping notifications.")
            return result

    for notif in config.notifications:
        if not notif.enabled:
            continue
        try:
            notifier_cls = get_notifier_class(notif.id)
            notifier = notifier_cls()
            await notifier.notify(result, notif.config)
        except Exception as e:
            errors.append(f"notifier {notif.id}: {e}")
            logger.exception("Notifier failed for %s", notif.id)

    store.set("last_fingerprint", fingerprint)

    # Mark pre-release as notified after successful send attempt (best-effort).
    for it in scraped:
        if it.source_id.startswith("python_prerelease"):
            target_version = str(it.metadata.get("target_version") or "")
            if target_version:
                store.set("python_prerelease_last_notified", target_version)
    return RunResult(items=result.items, errors=errors)
