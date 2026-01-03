from __future__ import annotations

import asyncio
import json
import os
import shutil
import tempfile
import traceback
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from urllib.request import getproxies

import httpx

from ..config import Settings
from ..models import CrawlRequest
from .crawler import crawl_to_markdown, download_images_and_rewrite_markdown
from .dates import utc_now
from .sources import available_sources, discover
from .storage import KnowledgeStore, item_id_from_url, normalize_url
from .translate import DeepSeekClient, translate_markdown_to_zh


def _format_error(e: BaseException) -> str:
    name = type(e).__name__

    chain: list[BaseException] = []
    seen: set[int] = set()
    cur: BaseException | None = e
    while cur is not None and id(cur) not in seen and len(chain) < 12:
        chain.append(cur)
        seen.add(id(cur))
        cur = getattr(cur, "__cause__", None) or getattr(cur, "__context__", None)

    # Prefer the deepest exception with a message (often contains the root cause,
    # e.g. Windows socket errors), falling back to a type chain.
    for ex in reversed(chain):
        msg = str(ex).strip()
        if msg:
            if ex is e:
                return f"{name}: {msg}"
            return f"{name} (cause {type(ex).__name__}: {msg})"

    if len(chain) >= 2:
        return f"{name} (cause {' -> '.join(type(ex).__name__ for ex in chain[1:])})"
    return name


def _proxy_env_flags() -> dict[str, bool]:
    keys = ["HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY"]
    flags: dict[str, bool] = {}
    for k in keys:
        flags[k] = bool(os.getenv(k) or os.getenv(k.lower()))
    return flags


def _redact_proxy_url(value: str) -> str:
    raw = (value or "").strip()
    if not raw:
        return raw

    # `urllib.request.getproxies()` may return bare "host:port".
    if "://" not in raw and ":" in raw and "/" not in raw:
        raw = f"http://{raw}"

    try:
        parts = urlsplit(raw)
    except Exception:
        return (value or "").strip()

    host = parts.hostname or ""
    if not host:
        return (value or "").strip()

    netloc = host
    if parts.port:
        netloc = f"{netloc}:{parts.port}"

    scheme = parts.scheme or "http"
    return f"{scheme}://{netloc}"


def _system_proxy_snapshot() -> dict[str, str]:
    try:
        proxy_info = getproxies() or {}
    except Exception:
        return {}

    out: dict[str, str] = {}
    for k in ("http", "https", "all"):
        v = proxy_info.get(k)
        if not v:
            continue
        out[k] = _redact_proxy_url(str(v))

    no = proxy_info.get("no")
    if no:
        raw = str(no).strip()
        out["no"] = raw if len(raw) <= 200 else (raw[:200] + "…")

    return out


@dataclass
class JobState:
    job_id: str
    status: str
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None

    total: int = 0
    done: int = 0
    created: int = 0
    skipped: int = 0
    failed: int = 0
    translated: int = 0

    stage: str | None = None
    current_source: str | None = None
    current_title: str | None = None
    current_url: str | None = None

    last_error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "total": self.total,
            "done": self.done,
            "created": self.created,
            "skipped": self.skipped,
            "failed": self.failed,
            "translated": self.translated,
            "stage": self.stage,
            "current_source": self.current_source,
            "current_title": self.current_title,
            "current_url": self.current_url,
            "last_error": self.last_error,
        }

    @staticmethod
    def from_dict(data: dict[str, Any]) -> "JobState":
        def dt(v: Any) -> datetime | None:
            if not v:
                return None
            try:
                return datetime.fromisoformat(str(v).replace("Z", "+00:00"))
            except Exception:
                return None

        return JobState(
            job_id=str(data.get("job_id") or ""),
            status=str(data.get("status") or "queued"),
            created_at=dt(data.get("created_at")) or utc_now(),
            started_at=dt(data.get("started_at")),
            finished_at=dt(data.get("finished_at")),
            total=int(data.get("total") or 0),
            done=int(data.get("done") or 0),
            created=int(data.get("created") or 0),
            skipped=int(data.get("skipped") or 0),
            failed=int(data.get("failed") or 0),
            translated=int(data.get("translated") or 0),
            stage=data.get("stage"),
            current_source=data.get("current_source"),
            current_title=data.get("current_title"),
            current_url=data.get("current_url"),
            last_error=data.get("last_error"),
        )


class JobManager:
    def __init__(self, *, settings: Settings, store: KnowledgeStore):
        self.settings = settings
        self.store = store
        self.jobs_dir = settings.knowledge_dir / "jobs"
        self.jobs_dir.mkdir(parents=True, exist_ok=True)
        self._lock = asyncio.Lock()
        self._jobs: dict[str, JobState] = {}

    def _job_path(self, job_id: str) -> Path:
        return self.jobs_dir / f"{job_id}.json"

    def _log_path(self, job_id: str) -> Path:
        return self.jobs_dir / f"{job_id}.log"

    def _log(self, job_id: str, message: str) -> None:
        try:
            ts = utc_now().isoformat()
            line = f"[{ts}] {message}\n"
            self._log_path(job_id).parent.mkdir(parents=True, exist_ok=True)
            with self._log_path(job_id).open("a", encoding="utf-8") as f:
                f.write(line)
        except Exception:
            pass

    async def create_job(self, req: CrawlRequest) -> JobState:
        job_id = uuid.uuid4().hex[:12]
        state = JobState(job_id=job_id, status="queued", created_at=utc_now(), stage="queued")
        async with self._lock:
            self._jobs[job_id] = state
        self._persist(state)
        self._log(job_id, f"Job created: sources={req.sources} limit_per_source={req.limit_per_source} translate={req.translate} force={req.force}")

        asyncio.create_task(self._run(job_id, req))
        return state

    async def get_job(self, job_id: str) -> JobState | None:
        async with self._lock:
            if job_id in self._jobs:
                return self._jobs[job_id]
        p = self._job_path(job_id)
        if not p.exists():
            return None
        try:
            return JobState.from_dict(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            return None

    def _persist(self, state: JobState) -> None:
        p = self._job_path(state.job_id)
        tmp = p.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(state.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(p)

    async def _update(self, job_id: str, **kwargs: Any) -> None:
        async with self._lock:
            state = self._jobs.get(job_id)
            if not state:
                return
            for k, v in kwargs.items():
                setattr(state, k, v)
        self._persist(state)

    async def _run(self, job_id: str, req: CrawlRequest) -> None:
        await self._update(job_id, status="running", started_at=utc_now(), last_error=None, stage="discovering")

        sources = req.sources or self.settings.sources
        allowed = {s["id"] for s in available_sources()}
        unknown = [s for s in sources if s not in allowed]
        if unknown:
            self._log(job_id, f"Ignoring unknown sources: {unknown}")
        sources = [s for s in sources if s in allowed]

        limit = req.limit_per_source or self.settings.max_per_source
        do_translate = bool(req.translate) and bool(self.settings.deepseek_token) and bool(self.settings.translate)
        force = bool(req.force)

        headers = {"User-Agent": self.settings.user_agent}
        deepseek = None
        if do_translate and self.settings.deepseek_token:
            deepseek = DeepSeekClient(
                token=self.settings.deepseek_token,
                base_url=self.settings.deepseek_base_url,
                model=self.settings.deepseek_model,
            )

        try:
            self._log(
                job_id,
                "Start: "
                f"sources={sources} limit={limit} translate={do_translate} force={force} "
                f"http_retries={self.settings.http_retries} trust_env={self.settings.http_trust_env} "
                f"proxy_env={_proxy_env_flags()} system_proxies={_system_proxy_snapshot()}",
            )

            client_primary = httpx.AsyncClient(
                headers=headers,
                follow_redirects=True,
                timeout=self.settings.http_timeout_s,
                trust_env=self.settings.http_trust_env,
            )
            client_fallback = None
            if self.settings.http_trust_env:
                client_fallback = httpx.AsyncClient(
                    headers=headers,
                    follow_redirects=True,
                    timeout=self.settings.http_timeout_s,
                    trust_env=False,
                )

            client = client_primary

            async def _call_http(label: str, fn):  # type: ignore[no-untyped-def]
                nonlocal client
                try:
                    return await fn(client)
                except httpx.RequestError as e:
                    if not client_fallback:
                        raise
                    other = client_fallback if client is client_primary else client_primary
                    self._log(
                        job_id,
                        f"{label} failed: trust_env={client is client_primary and self.settings.http_trust_env} "
                        f"err={_format_error(e)}; retrying trust_env={other is client_primary and self.settings.http_trust_env}",
                    )
                    out = await fn(other)
                    client = other
                    return out

            try:
                discovered_map: dict[str, tuple[str, str, str, datetime]] = {}
                discovery_errors: list[tuple[str, str]] = []
                for sid in sources:
                    self._log(job_id, f"Discovering: {sid}")
                    try:
                        items = await _call_http(
                            f"discover[{sid}]",
                            lambda c, _sid=sid: discover(client=c, source_id=_sid, limit=limit),
                        )
                    except Exception as e:
                        err = _format_error(e)
                        discovery_errors.append((sid, err))
                        await self._update(job_id, last_error=err)
                        self._log(job_id, f"Discover failed: {sid} err={err}")
                        continue

                    self._log(job_id, f"Discovered {len(items)} items from {sid}")
                    for it in items:
                        key = normalize_url(it.url) or it.url
                        if not key:
                            continue
                        if key in discovered_map:
                            continue
                        discovered_map[key] = (it.source, it.title, it.url, it.discovered_at)

                if not discovered_map and discovery_errors:
                    first_sid, first_err = discovery_errors[0]
                    raise RuntimeError(
                        f"discovery failed for all sources (count={len(discovery_errors)}): {first_sid} err={first_err}"
                    )

                discovered = list(discovered_map.values())
                await self._update(job_id, total=len(discovered), stage="processing")
                self._log(job_id, f"Total discovered items (deduped): {len(discovered)}")

                done = 0
                created = 0
                skipped = 0
                failed = 0
                translated = 0

                for source, title, url, discovered_at in discovered:
                    url_norm = normalize_url(url) or url
                    item_id_hint = item_id_from_url(url_norm)
                    existing_id = self.store.resolve_item_id(url)
                    if not existing_id:
                        fallback = item_id_from_url(url)
                        if self.store.exists(fallback):
                            existing_id = fallback

                    force_this = force
                    if source == "hackernoon_ai" and existing_id and not force:
                        meta = self.store.read_meta(existing_id) or {}
                        if meta.get("fetch_strategy") != "hackernoon_lite":
                            force_this = True
                            self._log(job_id, f"Repairing cached HackerNoon item with /lite: {existing_id}")

                    await self._update(
                        job_id,
                        stage="crawling",
                        current_source=source,
                        current_title=title,
                        current_url=url,
                    )
                    self._log(job_id, f"Item start: {source} {title} {url}")

                    if existing_id and not force_this:
                        self.store.index_urls(urls=[url], item_id=existing_id)

                        if do_translate and deepseek and not self.store.has_translation(existing_id):
                            await self._update(job_id, stage="translating", current_url=url)
                            md_en = self.store.read_markdown_en(existing_id)
                            if md_en:
                                try:
                                    md_zh = await asyncio.wait_for(
                                        translate_markdown_to_zh(
                                            client=client,
                                            deepseek=deepseek,
                                            markdown=md_en,
                                            max_chars_per_chunk=self.settings.translate_chunk_chars,
                                        ),
                                        timeout=self.settings.translate_timeout_s,
                                    )
                                    if md_zh.strip():
                                        self.store.write_translation(item_id=existing_id, markdown_zh=md_zh)
                                        translated += 1
                                        await self._update(job_id, translated=translated)
                                        self._log(job_id, f"Item translated (cached): {existing_id}")
                                except Exception as e:
                                    self._log(job_id, f"Translate failed (cached): {existing_id} err={e}")
                            await self._update(job_id, stage="processing", current_url=url)

                        done += 1
                        skipped += 1
                        await self._update(job_id, done=done, skipped=skipped)
                        self._log(job_id, f"Item skipped (cached): {existing_id}")
                        continue

                    if force_this and existing_id:
                        shutil.rmtree(self.store.item_dir(existing_id), ignore_errors=True)

                    try:
                        crawl = await asyncio.wait_for(
                            _call_http(
                                f"crawl[{url_norm}]",
                                lambda c: crawl_to_markdown(
                                    client=c,
                                    url=url,
                                    retries=self.settings.http_retries,
                                    backoff_s=self.settings.http_retry_backoff_s,
                                    log=lambda m, _job_id=job_id: self._log(_job_id, m),
                                ),
                            ),
                            timeout=self.settings.crawl_timeout_s,
                        )
                        final_url = crawl.final_url
                        page_title = crawl.title
                        md = crawl.markdown
                        canonical_url = normalize_url(final_url) or final_url
                        item_id = item_id_from_url(canonical_url)

                        existing_by_final = self.store.resolve_item_id(canonical_url)
                        if not existing_by_final:
                            if self.store.exists(item_id):
                                existing_by_final = item_id

                        if existing_by_final and not force_this:
                            self.store.index_urls(urls=[url, final_url, canonical_url], item_id=existing_by_final)
                            done += 1
                            skipped += 1
                            await self._update(job_id, done=done, skipped=skipped)
                            self._log(job_id, f"Item skipped (cached by canonical): {existing_by_final}")
                            continue

                        chosen_title = title or page_title
                        if page_title and (not chosen_title or chosen_title == url):
                            chosen_title = page_title

                        md2 = md
                        imgs: list[Path] = []
                        with tempfile.TemporaryDirectory(prefix=f"ai_raider_{job_id}_{item_id}_") as td:
                            img_dir = Path(td)
                            if self.settings.download_images:
                                await self._update(job_id, stage="images", current_url=final_url)
                                try:
                                    md2, imgs = await asyncio.wait_for(
                                        download_images_and_rewrite_markdown(
                                            client=client,
                                            base_url=final_url,
                                            item_id=item_id,
                                            download_dir=img_dir,
                                            markdown=md,
                                            max_images=self.settings.max_images,
                                            per_image_timeout_s=self.settings.image_timeout_s,
                                            max_image_bytes=self.settings.image_max_bytes,
                                        ),
                                        timeout=self.settings.images_timeout_s,
                                    )
                                except asyncio.TimeoutError:
                                    self._log(job_id, f"Image download timeout: {item_id}")
                                    md2, imgs = md, []

                            await self._update(job_id, stage="saving", current_url=final_url)
                            self.store.write_item(
                                item_id=item_id,
                                source=source,
                                url=canonical_url,
                                title=chosen_title,
                                discovered_at=discovered_at,
                                crawled_at=utc_now(),
                                markdown_en=md2,
                                markdown_zh=None,
                                image_files=imgs,
                                fetch_url=crawl.fetched_url,
                                fetch_strategy=crawl.fetch_strategy,
                            )
                            self.store.index_urls(urls=[url, final_url, canonical_url], item_id=item_id)

                        done += 1
                        created += 1
                        await self._update(job_id, done=done, created=created)
                        self._log(job_id, f"Item saved: {item_id} url={canonical_url}")

                        if do_translate and deepseek:
                            await self._update(job_id, stage="translating", current_url=final_url)
                            try:
                                md_zh = await asyncio.wait_for(
                                    translate_markdown_to_zh(
                                        client=client,
                                        deepseek=deepseek,
                                        markdown=md2,
                                        max_chars_per_chunk=self.settings.translate_chunk_chars,
                                    ),
                                    timeout=self.settings.translate_timeout_s,
                                )
                                if md_zh.strip():
                                    self.store.write_translation(item_id=item_id, markdown_zh=md_zh)
                                    translated += 1
                                    await self._update(job_id, translated=translated)
                                    self._log(job_id, f"Item translated: {item_id}")
                            except asyncio.TimeoutError:
                                self._log(job_id, f"Translate timeout: {item_id}")
                            except Exception as e:
                                self._log(job_id, f"Translate failed: {item_id} err={e}")
                            finally:
                                await self._update(job_id, stage="processing", current_url=final_url)
                    except Exception as e:
                        done += 1
                        failed += 1
                        err = _format_error(e)
                        await self._update(job_id, done=done, failed=failed, last_error=err)
                        self._log(job_id, f"Item failed: {item_id_hint} url={url_norm} err={err}\n{traceback.format_exc()}")

                await self._update(
                    job_id,
                    status="completed",
                    finished_at=utc_now(),
                    stage="completed",
                    current_source=None,
                    current_title=None,
                    current_url=None,
                )
                self._log(job_id, "Job completed")
            finally:
                try:
                    await client_primary.aclose()
                except Exception:
                    pass
                if client_fallback:
                    try:
                        await client_fallback.aclose()
                    except Exception:
                        pass
        except Exception as e:
            err = _format_error(e)
            await self._update(job_id, status="failed", finished_at=utc_now(), last_error=err, stage="failed")
            self._log(job_id, f"Job failed: err={err}\n{traceback.format_exc()}")
