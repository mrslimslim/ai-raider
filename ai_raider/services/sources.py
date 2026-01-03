from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urljoin

import feedparser
import httpx
from bs4 import BeautifulSoup

from .dates import utc_now


@dataclass(frozen=True)
class DiscoveredItem:
    source: str
    title: str
    url: str
    discovered_at: datetime


def available_sources() -> list[dict[str, object]]:
    return [
        {"id": "github_trending", "name": "GitHub Trending"},
        {"id": "hackernoon_ai", "name": "HackerNoon #ai"},
        {"id": "anthropic_engineering", "name": "Anthropic Engineering"},
    ]


AI_KEYWORDS = [
    "ai",
    "artificial intelligence",
    "llm",
    "large language model",
    "transformer",
    "diffusion",
    "multimodal",
    "agent",
    "rag",
    "embedding",
    "anthropic",
    "openai",
    "deepseek",
    "mistral",
    "llama",
    "qwen",
    "gemini",
]


def _keyword_score(text: str) -> int:
    t = text.lower()
    return sum(1 for k in AI_KEYWORDS if k in t)


async def discover_github_trending(
    *,
    client: httpx.AsyncClient,
    limit: int,
) -> list[DiscoveredItem]:
    url = "https://github.com/trending?since=daily"
    resp = await client.get(url)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")
    now = utc_now()

    scored: list[tuple[int, int, DiscoveredItem]] = []
    for row in soup.select("article.Box-row"):
        a = row.select_one("h2 a")
        if not a:
            continue
        href = a.get("href", "").strip()
        if not href:
            continue
        repo_url = urljoin("https://github.com", href)
        title = " ".join(a.get_text(" ", strip=True).split())

        desc_el = row.select_one("p")
        desc = desc_el.get_text(" ", strip=True) if desc_el else ""
        score = _keyword_score(title + " " + desc)

        scored.append(
            (score, len(scored), DiscoveredItem(source="github_trending", title=title, url=repo_url, discovered_at=now))
        )

    scored.sort(key=lambda t: (t[0], -t[1]), reverse=True)
    return [it for _, _, it in scored[:limit]]


def _rss_entry_datetime(entry: object) -> datetime:
    published_parsed = getattr(entry, "published_parsed", None)
    if published_parsed:
        try:
            return datetime(*published_parsed[:6], tzinfo=timezone.utc)
        except Exception:
            pass
    updated_parsed = getattr(entry, "updated_parsed", None)
    if updated_parsed:
        try:
            return datetime(*updated_parsed[:6], tzinfo=timezone.utc)
        except Exception:
            pass
    return utc_now()


async def discover_hackernoon_ai(
    *,
    client: httpx.AsyncClient,
    limit: int,
) -> list[DiscoveredItem]:
    feed_url = "https://hackernoon.com/tagged/ai/feed"
    resp = await client.get(feed_url)
    resp.raise_for_status()
    feed = feedparser.parse(resp.text)

    items: list[DiscoveredItem] = []
    for entry in feed.entries:
        title = str(entry.get("title", "")).strip()
        link = str(entry.get("link", "")).strip()
        if not title or not link:
            continue
        items.append(
            DiscoveredItem(
                source="hackernoon_ai",
                title=title,
                url=link,
                discovered_at=_rss_entry_datetime(entry),
            )
        )

    items.sort(key=lambda x: x.discovered_at, reverse=True)
    return items[:limit]


async def discover_anthropic_engineering(
    *,
    client: httpx.AsyncClient,
    limit: int,
) -> list[DiscoveredItem]:
    base = "https://www.anthropic.com"
    index_url = f"{base}/engineering"
    resp = await client.get(index_url)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")
    now = utc_now()

    seen: set[str] = set()
    items: list[DiscoveredItem] = []
    for a in soup.select("a[href]"):
        href = a.get("href", "").strip()
        if not href:
            continue
        if not href.startswith("/engineering/"):
            continue
        full_url = urljoin(base, href)
        if full_url in seen:
            continue
        seen.add(full_url)

        title = a.get_text(" ", strip=True)
        title = " ".join(title.split()) or full_url
        items.append(DiscoveredItem(source="anthropic_engineering", title=title, url=full_url, discovered_at=now))

    return items[:limit]


async def discover(
    *,
    client: httpx.AsyncClient,
    source_id: str,
    limit: int,
) -> list[DiscoveredItem]:
    if source_id == "github_trending":
        return await discover_github_trending(client=client, limit=limit)
    if source_id == "hackernoon_ai":
        return await discover_hackernoon_ai(client=client, limit=limit)
    if source_id == "anthropic_engineering":
        return await discover_anthropic_engineering(client=client, limit=limit)
    return []
