"""LLM summarize step."""

from __future__ import annotations

import logging
from typing import Any

from stackwatch.core.registry import register_step
from stackwatch.models.events import TransformedItem
from stackwatch.pipeline.base import PipelineItem, Step
from stackwatch.pipeline.context import PipelineContext

logger = logging.getLogger(__name__)

_DEFAULT_PROMPT = """You are summarizing a Python \"What's New\" page extract.

Hard requirements:
- Cover EVERYTHING listed under \"Summary – Release highlights\" (no omissions).
- Do not invent features, syntax, keywords, or APIs.
  If it isn't explicitly in the provided text, don't claim it.
- Prefer the exact PEP numbers/titles as written.
- If code blocks are present in the input, you may include them verbatim.
  Otherwise don't fabricate code.
- Include links:
  - Always include the \"What's New\" page URL.
  - For each PEP mentioned, include a PEP link like https://peps.python.org/pep-0810/ .
  - If the input contains docs links, include them where relevant.

Output format:
1) Title: \"Python X.Y pre-release highlights\" + link to What's New.
2) \"Summary – Release highlights\" section:
   - One bullet per highlight (no omissions).
   - Each bullet must include the relevant link(s) (PEP link if applicable).
3) \"Key changes by section\":
   - Brief bullets for other major sections you see in the page
     (language, stdlib, optimizations, C API, etc.).
4) \"Examples\":
   - Include code examples ONLY if present in the input.

Length constraint:
- The final output MUST fit in at most 3 Discord messages (<= 1900 chars each).
- Prioritize: Summary – Release highlights first; then the 3–6 most important
  additional changes from other sections.
"""
_DEFAULT_MAX_CHARS = 50_000


def _chunk_text(text: str, chunk_size: int) -> list[str]:
    if len(text) <= chunk_size:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        # Try to cut at a paragraph boundary.
        cut = text.rfind("\n\n", start, end)
        if cut == -1 or cut <= start + 1000:
            cut = end
        chunks.append(text[start:cut])
        start = cut
    return [c.strip() for c in chunks if c.strip()]


def _items_to_plain_text(items: list[PipelineItem], max_chars: int) -> str:
    parts: list[str] = []
    for it in items:
        header = f"## {it.title or it.id}\nURL: {it.url}\n"
        parts.append(header + (it.text or ""))
    text = "\n\n---\n\n".join(parts)
    if len(text) > max_chars:
        text = text[:max_chars]
    return text


@register_step("summarize")
class SummarizeStep(Step):
    """Concatenate item text and ask the configured LLM for a summary."""

    async def run(
        self,
        items: list[PipelineItem],
        context: PipelineContext,
        step_config: dict[str, Any],
    ) -> list[PipelineItem]:
        if context.llm is None:
            raise RuntimeError(
                "summarize step requires an LLM provider; "
                "check llm.provider and api_key in config.yml"
            )
        max_chars = int(step_config.get("max_chars") or _DEFAULT_MAX_CHARS)
        prompt = str(step_config.get("prompt") or _DEFAULT_PROMPT)
        model = step_config.get("model")
        model_s = str(model) if model not in (None, "") else None

        blob = _items_to_plain_text(items, max_chars=max_chars)
        # Chunk the entire page content so we can summarize every section.
        # First pass: per-chunk notes. Second pass: merge into final digest.
        chunk_size = int(step_config.get("chunk_chars") or 12_000)
        chunk_notes: list[str] = []
        for idx, chunk in enumerate(_chunk_text(blob, chunk_size)):
            messages = [
                {"role": "system", "content": "You are a helpful assistant."},
                {
                    "role": "user",
                    "content": (
                        "Extract factual notes from this chunk for a later merge.\n"
                        "Rules: don't invent anything; keep PEP numbers/titles as-is; "
                        "keep URLs.\n\n"
                        f"CHUNK {idx + 1}:\n{chunk}"
                    ),
                },
            ]
            note = await context.llm.complete(messages, model=model_s)
            chunk_notes.append(note.text.strip())

        merge_messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {
                "role": "user",
                "content": (
                    f"{prompt}\n\nSOURCE NOTES (all chunks):\n\n" + "\n\n---\n\n".join(chunk_notes)
                ),
            },
        ]
        resp = await context.llm.complete(merge_messages, model=model_s)
        logger.info("Summarize step produced %d chars", len(resp.text))
        source_ids = sorted({getattr(it, "source_id", "") for it in items})
        sid = ",".join(source_ids) if source_ids else "unknown"
        return [
            TransformedItem(
                id="summary",
                source_id=sid,
                title="Pipeline summary",
                url="",
                text=resp.text,
                metadata={"model": resp.model},
                step_id=self.plugin_id,
            )
        ]
