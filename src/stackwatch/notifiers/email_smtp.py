"""SMTP email notifier (uses a thread pool for stdlib smtplib)."""

from __future__ import annotations

import asyncio
import logging
import smtplib
from email.message import EmailMessage
from typing import Any

from stackwatch.core.registry import register_notifier
from stackwatch.models.results import RunResult
from stackwatch.notifiers.base import Notifier

logger = logging.getLogger(__name__)

_MAX_ITEM_CHARS = 4000


def _run_result_to_text(result: RunResult) -> str:
    lines: list[str] = ["Stackwatch run complete."]
    if result.errors:
        lines.append("Errors:")
        lines.extend(f"- {e}" for e in result.errors)
    lines.append("")
    lines.append(f"Items: {len(result.items)}")
    for it in result.items:
        title = getattr(it, "title", "") or getattr(it, "id", "item")
        url = getattr(it, "url", "")
        text = (getattr(it, "text", "") or "")[:_MAX_ITEM_CHARS]
        step_id = getattr(it, "step_id", "")
        if step_id:
            lines.append(f"\n### {title} [{step_id}]\n{text}")
        else:
            lines.append(f"\n### {title}\n{url}\n{text}")
    return "\n".join(lines)


def _send_smtp_sync(
    *,
    host: str,
    port: int,
    username: str,
    password: str,
    from_addr: str,
    to_addrs: list[str],
    subject: str,
    body: str,
    use_tls: bool,
) -> None:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = ", ".join(to_addrs)
    msg.set_content(body)

    with smtplib.SMTP(host, port, timeout=60) as smtp:
        if use_tls:
            smtp.starttls()
        if username:
            smtp.login(username, password)
        smtp.send_message(msg)


@register_notifier("email_smtp")
class SmtpEmailNotifier(Notifier):
    async def notify(self, run_result: RunResult, config: dict[str, Any]) -> None:
        host = str(config.get("host") or "").strip()
        if not host:
            raise ValueError("email_smtp notifier requires host in config")
        port = int(config.get("port") or 587)
        username = str(config.get("username") or "")
        password = str(config.get("password") or "")
        from_addr = str(config.get("from_addr") or config.get("from") or "").strip()
        to_raw = config.get("to_addrs") or config.get("to") or []
        if isinstance(to_raw, str):
            to_addrs = [to_raw]
        else:
            to_addrs = [str(x).strip() for x in to_raw if str(x).strip()]
        if not from_addr or not to_addrs:
            raise ValueError("email_smtp notifier requires from_addr and to_addrs")
        prefix = str(config.get("subject_prefix") or "[Stackwatch] ")
        subject = f"{prefix}Run notification"
        use_tls = bool(config.get("use_tls", True))
        body = _run_result_to_text(run_result)

        await asyncio.to_thread(
            _send_smtp_sync,
            host=host,
            port=port,
            username=username,
            password=password,
            from_addr=from_addr,
            to_addrs=to_addrs,
            subject=subject,
            body=body,
            use_tls=use_tls,
        )
        logger.info("SMTP notification sent to %s", to_addrs)
