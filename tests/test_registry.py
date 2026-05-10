"""Registry decorator tests."""

from __future__ import annotations

import stackwatch.plugins  # noqa: F401
from stackwatch.core.registry import list_plugins


def test_list_plugins_contains_builtins() -> None:
    p = list_plugins()
    assert "python_prerelease" in p["scrapers"]
    assert "summarize" in p["steps"]
    assert "discord" in p["notifiers"]
    assert "email_smtp" in p["notifiers"]
    assert "groq" in p["llm_providers"]
    assert "openai" in p["llm_providers"]
