"""Load `config.yml`, expand `${ENV_VAR}` in strings, validate with Pydantic."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import yaml

from stackwatch.config.schema import StackwatchConfig
from stackwatch.core.exceptions import ConfigError

_ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


def _load_dotenv_file(dotenv_path: Path) -> None:
    """
    Minimal .env loader for local runs.

    Docker Compose already injects env via `env_file`, but `uv run ...` does not.
    We only set vars that are not already present in the environment.
    """
    if not dotenv_path.is_file():
        return
    try:
        for line in dotenv_path.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if "=" not in s:
                continue
            k, v = s.split("=", 1)
            key = k.strip()
            val = v.strip().strip("'").strip('"')
            if not key:
                continue
            os.environ.setdefault(key, val)
    except OSError:
        return


def expand_env_vars(value: Any) -> Any:
    """Recursively replace ``${VAR}`` in strings with ``os.environ.get(VAR, '')``."""

    if isinstance(value, str):

        def repl(match: re.Match[str]) -> str:
            return os.environ.get(match.group(1), "")

        return _ENV_PATTERN.sub(repl, value)
    if isinstance(value, dict):
        return {k: expand_env_vars(v) for k, v in value.items()}
    if isinstance(value, list):
        return [expand_env_vars(v) for v in value]
    return value


def load_raw_yaml(path: Path) -> Any:
    if not path.is_file():
        raise ConfigError(f"Config file not found: {path}")
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as e:
        raise ConfigError(f"Cannot read config: {path}") from e
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise ConfigError(f"Invalid YAML in {path}: {e}") from e
    if data is None:
        raise ConfigError("Config YAML is empty")
    if not isinstance(data, dict):
        raise ConfigError("Config YAML root must be a mapping")
    return data


def load_config(path: Path | str = "config.yml") -> StackwatchConfig:
    """Load, expand env vars, and validate configuration."""
    p = Path(path)
    _load_dotenv_file(p.parent / ".env")
    raw = load_raw_yaml(p)
    expanded = expand_env_vars(raw)
    try:
        return StackwatchConfig.model_validate(expanded)
    except Exception as e:
        raise ConfigError(f"Invalid configuration schema: {e}") from e
