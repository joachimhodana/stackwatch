"""Tests for env interpolation and config validation."""

from __future__ import annotations

from pathlib import Path

import pytest

from stackwatch.config.loader import expand_env_vars, load_config
from stackwatch.core.exceptions import ConfigError


def test_expand_env_vars_nested(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SW_TEST_KEY", "hello")
    data = {"a": "${SW_TEST_KEY}", "nested": {"b": "x-${SW_TEST_KEY}-y"}}
    assert expand_env_vars(data) == {"a": "hello", "nested": {"b": "x-hello-y"}}


def test_load_config_expands_and_validates(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MY_SECRET", "abc123")
    cfg_path = tmp_path / "cfg.yml"
    cfg_path.write_text(
        """
llm:
  provider: openai
  api_key: ${MY_SECRET}
  base_url: https://api.openai.com/v1
  default_model: gpt-4o-mini
sources: []
pipeline:
  steps: []
notifications: []
""".strip(),
        encoding="utf-8",
    )
    cfg = load_config(cfg_path)
    assert cfg.llm.api_key == "abc123"


def test_load_config_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "nope.yml")
