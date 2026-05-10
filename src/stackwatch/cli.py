"""Typer CLI entrypoint."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Annotated

import typer

import stackwatch.plugins  # noqa: F401
from stackwatch.config.loader import load_config
from stackwatch.core.registry import list_plugins

app = typer.Typer(no_args_is_help=True, help="Stackwatch: scrape → pipeline → notify.")

DEFAULT_CONFIG = Path("config.yml")


@app.command()
def run(
    config: Annotated[
        Path | None,
        typer.Option("--config", "-c", help="Path to config.yml"),
    ] = None,
    force: Annotated[
        bool,
        typer.Option("--force", help="Bypass dedupe/gating and always notify (testing)."),
    ] = False,
) -> None:
    """Run all enabled sources, pipeline steps, and notifiers."""
    from stackwatch.core.run import run_once

    cfg_path = config or DEFAULT_CONFIG
    result = asyncio.run(run_once(cfg_path, force=force))
    if result.errors:
        for e in result.errors:
            typer.secho(e, err=True, fg=typer.colors.RED)
        raise typer.Exit(code=1)
    typer.echo(f"Done. Items: {len(result.items)}")


@app.command("validate-config")
def validate_config(
    config: Annotated[
        Path | None,
        typer.Option("--config", "-c"),
    ] = None,
) -> None:
    """Load and validate configuration (env vars expanded from the process environment)."""
    cfg_path = config or DEFAULT_CONFIG
    load_config(cfg_path)
    typer.echo("Configuration OK.")


@app.command("list-plugins")
def list_plugins_cmd() -> None:
    """Print registered scrapers, steps, notifiers, and LLM providers."""
    typer.echo(json.dumps(list_plugins(), indent=2))


def main() -> None:
    app()


if __name__ == "__main__":
    main()
