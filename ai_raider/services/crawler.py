from __future__ import annotations

import asyncio
import random
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin, urlparse, urlsplit, urlunsplit

import httpx
from crawl4ai.content_scraping_strategy import LXMLWebScrapingStrategy
from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator

from .storage import normalize_url


@dataclass(frozen=True)
class CrawlOutput:
    final_url: str
    title: str | None
    markdown: str
    fetched_url: str | None = None
    fetch_strategy: str | None = None


class CrawlError(RuntimeError):
    pass


_MD_IMAGE_RE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


_RETRY_STATUS_CODES = {408, 429, 500, 502, 503, 504}


def _exc_name(e: BaseException) -> str:
    msg = str(e).strip()
    if msg:
        return f"{type(e).__name__}: {msg}"
    return type(e).__name__


async def _get_with_retries(
    client: httpx.AsyncClient,
    url: str,
    *,
    retries: int,
    backoff_s: float,
    log: Callable[[str], None] | None,
    label: str,
) -> httpx.Response:
    last_exc: BaseException | None = None
    max_attempts = max(1, retries + 1)

    for attempt in range(max_attempts):
        try:
            resp = await client.get(url)
            try:
                resp.raise_for_status()
            except httpx.HTTPStatusError as e:
                status = e.response.status_code if e.response else None
                if status in _RETRY_STATUS_CODES and attempt < max_attempts - 1:
                    if log:
                        log(f"Retryable HTTP {status} for {label} attempt={attempt+1}/{max_attempts} url={url}")
                    await resp.aclose()
                    raise
                raise
            return resp
        except (httpx.RequestError, httpx.HTTPStatusError) as e:
            if isinstance(e, httpx.HTTPStatusError):
                status = e.response.status_code if e.response else None
                retryable = status in _RETRY_STATUS_CODES
            else:
                retryable = True

            last_exc = e
            if attempt >= max_attempts - 1 or not retryable:
                raise

            sleep_s = backoff_s * (2**attempt) + random.uniform(0.0, max(0.05, backoff_s * 0.25))
            if log:
                log(f"Retrying {label} attempt={attempt+2}/{max_attempts} after={sleep_s:.2f}s err={_exc_name(e)} url={url}")
            await asyncio.sleep(sleep_s)

    raise last_exc if last_exc else CrawlError(f"request failed: {url}")


def _extract_image_urls(markdown: str) -> list[str]:
    urls: list[str] = []
    for m in _MD_IMAGE_RE.finditer(markdown or ""):
        u = (m.group(1) or "").strip()
        if u:
            urls.append(u)
    return urls


def _guess_ext(url: str, content_type: str | None) -> str:
    path = urlparse(url).path
    if "." in path.rsplit("/", 1)[-1]:
        ext = "." + path.rsplit(".", 1)[-1].lower()
        if 1 < len(ext) <= 6:
            return ext
    if not content_type:
        return ".img"
    ct = content_type.split(";", 1)[0].strip().lower()
    return {
        "image/jpeg": ".jpg",
        "image/jpg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
        "image/gif": ".gif",
        "image/svg+xml": ".svg",
        "image/avif": ".avif",
    }.get(ct, ".img")


def _is_hackernoon_url(url: str) -> bool:
    try:
        host = (urlsplit(url).netloc or "").lower()
    except Exception:
        return False
    return host in {"hackernoon.com", "www.hackernoon.com"}


def _hackernoon_article_url(url: str) -> str:
    norm = normalize_url(url)
    try:
        parts = urlsplit(norm)
    except Exception:
        return norm
    if parts.netloc.lower() not in {"hackernoon.com", "www.hackernoon.com"}:
        return norm
    netloc = "hackernoon.com" if parts.netloc.lower() == "www.hackernoon.com" else parts.netloc
    path = parts.path or "/"
    if path.startswith("/lite/"):
        path = path[len("/lite") :]
        if not path.startswith("/"):
            path = "/" + path
        if path == "":
            path = "/"
    return urlunsplit((parts.scheme, netloc, path, parts.query, ""))


def _hackernoon_lite_url(article_url: str) -> str:
    try:
        parts = urlsplit(article_url)
    except Exception:
        return article_url
    scheme = parts.scheme or "https"
    netloc = parts.netloc
    path = parts.path or "/"
    if not path.startswith("/"):
        path = "/" + path
    if path.startswith("/lite/"):
        lite_path = path
    else:
        lite_path = "/lite" + path
    return urlunsplit((scheme, netloc, lite_path, "", ""))


async def crawl_to_markdown(
    *,
    client: httpx.AsyncClient,
    url: str,
    retries: int = 2,
    backoff_s: float = 0.8,
    log: Callable[[str], None] | None = None,
) -> CrawlOutput:
    strategy = "default"
    fetch_url = url
    final_url = None

    if _is_hackernoon_url(url):
        strategy = "hackernoon_lite"
        final_url = _hackernoon_article_url(url)
        fetch_url = _hackernoon_lite_url(final_url)

    resp = await _get_with_retries(
        client,
        fetch_url,
        retries=retries,
        backoff_s=backoff_s,
        log=log,
        label=f"crawl_fetch[{strategy}]",
    )
    fetched_final = str(resp.url)

    html = resp.text or ""
    scraper = LXMLWebScrapingStrategy()
    base_url = final_url or fetched_final
    scraping_result = await scraper.ascrap(base_url, html)

    # If Hackernoon lite fails (rare), fall back to the original URL.
    if strategy == "hackernoon_lite" and not scraping_result.success:
        strategy = "default"
        resp2 = await _get_with_retries(
            client,
            url,
            retries=retries,
            backoff_s=backoff_s,
            log=log,
            label="crawl_fetch[fallback_default]",
        )
        fetched_final = str(resp2.url)
        html = resp2.text or ""
        base_url = fetched_final
        scraping_result = await scraper.ascrap(base_url, html)

    if not scraping_result.success:
        raise CrawlError(f"scrape failed: {base_url}")

    generator = DefaultMarkdownGenerator()
    md_result = await asyncio.to_thread(
        generator.generate_markdown,
        scraping_result.cleaned_html or html,
        base_url=base_url,
        citations=False,
    )
    markdown = md_result.raw_markdown or ""
    title = None
    if scraping_result.metadata:
        title = scraping_result.metadata.get("title") or None

    out_final_url = final_url or fetched_final
    return CrawlOutput(
        final_url=out_final_url,
        title=title,
        markdown=markdown,
        fetched_url=fetched_final,
        fetch_strategy=strategy,
    )


async def download_images_and_rewrite_markdown(
    *,
    client: httpx.AsyncClient,
    base_url: str,
    item_id: str,
    download_dir: Path,
    markdown: str,
    max_images: int = 10,
    per_image_timeout_s: float = 8.0,
    max_image_bytes: int = 8 * 1024 * 1024,
) -> tuple[str, list[Path]]:
    """
    Download image URLs referenced in markdown, rewrite them to local served paths,
    and return (rewritten_markdown, downloaded_files).
    """
    found = _extract_image_urls(markdown)
    if not found:
        return markdown, []

    downloaded: list[Path] = []
    seen_abs: set[str] = set()
    rewritten = markdown

    download_dir.mkdir(parents=True, exist_ok=True)

    for i, raw in enumerate(found):
        if len(downloaded) >= max_images:
            break
        if raw.startswith("data:"):
            continue
        if raw.startswith("/knowledge/items/"):
            continue

        abs_url = urljoin(base_url, raw)
        if abs_url in seen_abs:
            continue
        seen_abs.add(abs_url)

        out: Path | None = None
        try:
            async with client.stream("GET", abs_url, timeout=per_image_timeout_s) as r:
                r.raise_for_status()
                ct = r.headers.get("content-type")
                if ct and not ct.lower().startswith("image/"):
                    continue

                clen = r.headers.get("content-length")
                try:
                    if clen and int(clen) > max_image_bytes:
                        continue
                except Exception:
                    pass

                ext = _guess_ext(abs_url, ct)
                filename = f"img_{i+1:02d}{ext}"
                out = download_dir / filename

                size = 0
                with out.open("wb") as f:
                    async for chunk in r.aiter_bytes():
                        if not chunk:
                            continue
                        size += len(chunk)
                        if size > max_image_bytes:
                            raise ValueError("image too large")
                        f.write(chunk)
        except Exception:
            if out and out.exists():
                try:
                    out.unlink()
                except Exception:
                    pass
            continue

        if not out:
            continue

        downloaded.append(out)
        served_path = f"/knowledge/items/{item_id}/assets/{out.name}"
        rewritten = rewritten.replace(raw, served_path)
        rewritten = rewritten.replace(abs_url, served_path)

    return rewritten, downloaded
