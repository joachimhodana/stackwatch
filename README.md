# Stackwatch

Be up to date with latest releases of your favorite projects.

## Requirements

- Python 3.11+
- [uv](https://github.com/astral-sh/uv)

## Quick start

```bash
uv sync --extra dev
cp .env.example .env
# Edit .env and config.yml
uv run stackwatch validate-config
uv run stackwatch run
```

## Docker

```bash
cp .env.example .env
docker compose up --build
```

## Configuration

- **`config.yml`** — single YAML file at the repo root (mounted in Docker).
- **`.env`** — secrets; reference in YAML as `${VAR_NAME}` (expanded before validation).

Each `sources` entry uses `id` as the **scraper plugin id** (e.g. `python_docs`). Optional `source_id` sets the label stored on scraped items when you use the same scraper type multiple times (defaults to `{id}-{index}`).

See `.env.example` and `config.yml` for shape.

## Extending

- **Scrapers**: subclass `stackwatch.scrapers.base.Scraper`, register with `@register_scraper("id")`.
- **Pipeline steps**: subclass `stackwatch.pipeline.base.Step`, register with `@register_step("id")`.
- **Notifiers**: subclass `stackwatch.notifiers.base.Notifier`, register with `@register_notifier("id")`.
- **LLM providers**: subclass `stackwatch.llm.base.LLMProvider`, register with `@register_llm_provider("id")`.

Import `stackwatch.plugins` in your app (or add a local package) so decorators run and populate the registry.

## CLI

- `stackwatch run` — scrape → pipeline → notify
- `stackwatch validate-config` — load and validate `config.yml`
- `stackwatch list-plugins` — list registered scrapers, steps, notifiers, LLM providers
