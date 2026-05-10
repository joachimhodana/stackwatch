"""Plugin registries for scrapers, steps, notifiers, and LLM providers."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from stackwatch.core.exceptions import PluginNotFoundError

if TYPE_CHECKING:
    from stackwatch.llm.base import LLMProvider
    from stackwatch.notifiers.base import Notifier
    from stackwatch.pipeline.base import Step
    from stackwatch.scrapers.base import Scraper

_scrapers: dict[str, type[Scraper]] = {}
_steps: dict[str, type[Step]] = {}
_notifiers: dict[str, type[Notifier]] = {}
_llm_providers: dict[str, type[LLMProvider]] = {}


def register_scraper(plugin_id: str) -> Callable[[type[Scraper]], type[Scraper]]:
    def deco(cls: type[Scraper]) -> type[Scraper]:
        _scrapers[plugin_id] = cls
        cls.plugin_id = plugin_id
        return cls

    return deco


def register_step(plugin_id: str) -> Callable[[type[Step]], type[Step]]:
    def deco(cls: type[Step]) -> type[Step]:
        _steps[plugin_id] = cls
        cls.plugin_id = plugin_id
        return cls

    return deco


def register_notifier(plugin_id: str) -> Callable[[type[Notifier]], type[Notifier]]:
    def deco(cls: type[Notifier]) -> type[Notifier]:
        _notifiers[plugin_id] = cls
        cls.plugin_id = plugin_id
        return cls

    return deco


def register_llm_provider(plugin_id: str) -> Callable[[type[LLMProvider]], type[LLMProvider]]:
    def deco(cls: type[LLMProvider]) -> type[LLMProvider]:
        _llm_providers[plugin_id] = cls
        cls.plugin_id = plugin_id
        return cls

    return deco


def get_scraper_class(plugin_id: str) -> type[Scraper]:
    try:
        return _scrapers[plugin_id]
    except KeyError as e:
        raise PluginNotFoundError(f"Unknown scraper id: {plugin_id!r}") from e


def get_step_class(plugin_id: str) -> type[Step]:
    try:
        return _steps[plugin_id]
    except KeyError as e:
        raise PluginNotFoundError(f"Unknown pipeline step id: {plugin_id!r}") from e


def get_notifier_class(plugin_id: str) -> type[Notifier]:
    try:
        return _notifiers[plugin_id]
    except KeyError as e:
        raise PluginNotFoundError(f"Unknown notifier id: {plugin_id!r}") from e


def get_llm_provider_class(plugin_id: str) -> type[LLMProvider]:
    try:
        return _llm_providers[plugin_id]
    except KeyError as e:
        raise PluginNotFoundError(f"Unknown LLM provider id: {plugin_id!r}") from e


def list_plugins() -> dict[str, list[str]]:
    return {
        "scrapers": sorted(_scrapers),
        "steps": sorted(_steps),
        "notifiers": sorted(_notifiers),
        "llm_providers": sorted(_llm_providers),
    }
