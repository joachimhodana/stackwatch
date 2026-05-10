"""Discord incoming webhook notifier."""

from __future__ import annotations

import json
import logging
from typing import Any

import httpx

from stackwatch.core.registry import register_notifier
from stackwatch.models.results import RunResult
from stackwatch.notifiers.base import Notifier

logger = logging.getLogger(__name__)

_DISCORD_MAX = 1900
_MAX_ITEM_CHARS = 4000
_MAX_MESSAGES = 3


def _split_markdown_for_discord(text: str, limit: int) -> list[str]:
    """
    Split text into <=limit chunks without truncating.

    Tries hard not to break triple-backtick code fences:
    - If a chunk ends while a fence is open, it closes it with ``` and reopens in the next chunk.
    """
    if len(text) <= limit:
        return [text]

    lines = text.splitlines(keepends=True)
    chunks: list[str] = []
    buf = ""
    in_fence = False
    fence_open_line = "```"

    def flush() -> None:
        nonlocal buf, in_fence
        if not buf:
            return
        out = buf
        if in_fence and not out.rstrip().endswith("```"):
            out = out.rstrip("\n") + "\n```\n"
        chunks.append(out)
        buf = ""

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.lstrip()
        if stripped.startswith("```"):
            # Toggle fence. Keep the exact opening line to reopen later (e.g. ```python).
            if not in_fence:
                fence_open_line = stripped.rstrip("\n")
                in_fence = True
            else:
                in_fence = False

        # If this line would overflow, flush first.
        if buf and len(buf) + len(line) > limit:
            flush()
            # If we were inside a fence, reopen in the next chunk.
            if in_fence:
                buf += fence_open_line + "\n"
            continue

        buf += line
        i += 1

    flush()
    return [c.rstrip("\n") for c in chunks if c.strip()]


def _run_result_to_discord_text(result: RunResult) -> str:
    # Keep Discord payload minimal and stable.
    if not result.items:
        if result.errors:
            return "Errors:\n" + "\n".join(f"- {e}" for e in result.errors)
        return "No items."

    # Prefer pipeline output (steps) only; never dump raw scraped content to Discord.
    stepped = [it for it in result.items if bool(getattr(it, "step_id", ""))]
    if stepped:
        items = stepped
    else:
        items = []
        if result.errors:
            return "Errors:\n" + "\n".join(f"- {e}" for e in result.errors)
        return "No summarized output (pipeline produced no step results)."

    if len(items) == 1:
        # If pipeline produced a single summary, send just the summary text.
        only = items[0]
        body = str(getattr(only, "text", "") or "")
        return body.strip() or str(getattr(only, "title", "") or "Item")

    parts: list[str] = []
    if result.errors:
        parts.append("Errors:\n" + "\n".join(f"- {e}" for e in result.errors))
    for it in items:
        title = getattr(it, "title", "") or getattr(it, "id", "item")
        url = getattr(it, "url", "")
        text = (getattr(it, "text", "") or "")[:_MAX_ITEM_CHARS]
        if url:
            parts.append(f"### {title}\n{url}\n{text}")
        else:
            parts.append(f"### {title}\n{text}")
    return "\n\n".join(parts).strip()


@register_notifier("discord")
class DiscordWebhookNotifier(Notifier):
    async def notify(self, run_result: RunResult, config: dict[str, Any]) -> None:
        webhook_url = str(config.get("webhook_url") or "").strip()
        if not webhook_url:
            raise ValueError("discord notifier requires webhook_url in config")

        text = _run_result_to_discord_text(run_result)
        chunks = _split_markdown_for_discord(text, _DISCORD_MAX)

        async with httpx.AsyncClient(timeout=30.0) as client:
            if len(chunks) <= _MAX_MESSAGES:
                for idx, chunk in enumerate(chunks):
                    payload = {"content": chunk}
                    r = await client.post(webhook_url, json=payload)
                    r.raise_for_status()
                    logger.info("Discord webhook delivered %d/%d", idx + 1, len(chunks))
                return

            # Too long: send first messages, then attach the full content as a file.
            for idx, chunk in enumerate(chunks[: _MAX_MESSAGES - 1]):
                payload = {"content": chunk}
                r = await client.post(webhook_url, json=payload)
                r.raise_for_status()
                logger.info("Discord webhook delivered %d/%d", idx + 1, _MAX_MESSAGES)

            payload_json = {"content": chunks[_MAX_MESSAGES - 1]}
            files: list[tuple[str, tuple[str | None, bytes | str, str]]] = [
                ("payload_json", (None, json.dumps(payload_json), "application/json")),
                (
                    "file",
                    ("stackwatch.txt", text.encode("utf-8"), "text/plain; charset=utf-8"),
                ),
            ]
            r = await client.post(webhook_url, files=files)
            r.raise_for_status()
            logger.info(
                "Discord webhook delivered %d/%d with attachment",
                _MAX_MESSAGES,
                _MAX_MESSAGES,
            )
