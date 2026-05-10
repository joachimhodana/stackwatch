"""Track Python docs pre-release/stable transitions and 'What's New' changes."""

from __future__ import annotations

import hashlib
from typing import Any
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup
from bs4.element import Tag

from stackwatch.core.registry import register_scraper
from stackwatch.models.events import ScrapedItem
from stackwatch.scrapers.base import Scraper


@register_scraper("python_prerelease")
class PythonPreReleaseScraper(Scraper):
    async def scrape(self, source_id: str, config: dict[str, Any]) -> list[ScrapedItem]:
        _ = config
        base = "https://docs.python.org/3.14/"

        async with httpx.AsyncClient(follow_redirects=True, timeout=30.0) as client:
            resp = await client.get(base)
            resp.raise_for_status()
            html = resp.text

        soup = BeautifulSoup(html, "html.parser")
        # The homepage contains "Docs by version".
        versions: list[tuple[str, str]] = []
        for a in soup.find_all("a", href=True):
            label = a.get_text(" ", strip=True)
            href = a["href"].strip()
            if not label.startswith("Python "):
                continue
            if "/3." not in href:
                continue
            versions.append((label, urljoin(base, href)))

        prerelease = [v for v in versions if "(pre-release)" in v[0]]
        indev = [v for v in versions if "(in development)" in v[0]]
        stable = [v for v in versions if "(stable)" in v[0]]

        # Target only the pre-release line. If there's no pre-release, don't emit anything.
        if not prerelease:
            return []

        label, doc_url = prerelease[0]
        # Extract X.Y from https://docs.python.org/3.15/
        parts = [p for p in doc_url.split("/") if p]
        ver = parts[-1] if parts else "3.15"
        whatsnew_url = urljoin(doc_url.rstrip("/") + "/", f"whatsnew/{ver}.html")

        # Fetch What's New and extract the full page (headings + paragraphs + code blocks).
        # We keep it as a text stream; summarization will chunk it on the LLM side.
        async with httpx.AsyncClient(follow_redirects=True, timeout=30.0) as client:
            wn = await client.get(whatsnew_url)
            wn.raise_for_status()
            wn_html = wn.text

        wn_soup = BeautifulSoup(wn_html, "html.parser")
        main = wn_soup.find("main") or wn_soup.find("article") or wn_soup.find("body")
        extracted: list[str] = []
        if isinstance(main, Tag):
            for el in main.find_all(["h2", "h3", "p", "pre"], limit=1500):
                if el.name == "pre":
                    code = el.get_text("\n", strip=True)
                    if code:
                        extracted.append("```python\n" + code + "\n```")
                else:
                    t = el.get_text(" ", strip=True)
                    if t:
                        extracted.append(t)

        text = "\n\n".join(
            [
                f"Pre-release detected: {label}",
                f"Docs: {doc_url}",
                f"What's New: {whatsnew_url}",
                "",
                "Context:",
                *(f"- {stable_label}" for stable_label, _ in stable[:5]),
                "",
                "What's New content (raw extract for summarization):",
                *extracted,
            ]
        ).strip()

        seed = (source_id + ver + wn_html[:2000]).encode("utf-8")
        item_id = hashlib.sha256(seed).hexdigest()[:16]
        return [
            ScrapedItem(
                id=item_id,
                source_id=source_id,
                title=f"Python {ver} pre-release",
                url=whatsnew_url,
                text=text,
                metadata={
                    "target_version": ver,
                    "doc_url": doc_url,
                    "whatsnew_url": whatsnew_url,
                    "stable": stable,
                    "indev": indev,
                },
            )
        ]

