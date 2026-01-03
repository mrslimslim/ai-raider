from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from .config import load_settings
from .models import (
    CrawlJobCreated,
    CrawlRequest,
    ItemDetail,
    ItemSummary,
    JobStatus,
    SourceInfo,
)
from .services.jobs import JobManager
from .services.sources import available_sources
from .services.storage import KnowledgeStore, _parse_dt


ROOT_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT_DIR / "web"

settings = load_settings()
store = KnowledgeStore(settings.knowledge_dir)
jobs = JobManager(settings=settings, store=store)

app = FastAPI(title="AI Raider · Edge AI Finder")

app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")
app.mount(
    "/knowledge/items",
    StaticFiles(directory=str(settings.knowledge_dir / "items")),
    name="knowledge-items",
)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(str(WEB_DIR / "index.html"))


@app.get("/api/health")
def health() -> dict[str, object]:
    return {"ok": True}


@app.get("/api/sources")
def list_sources() -> dict[str, object]:
    enabled = set(settings.sources)
    out = [
        SourceInfo(id=s["id"], name=s["name"], enabled_by_default=s["id"] in enabled).model_dump()
        for s in available_sources()
    ]
    return {"sources": out}


@app.post("/api/crawl", response_model=CrawlJobCreated)
async def start_crawl(req: CrawlRequest) -> CrawlJobCreated:
    if req.sources:
        allowed = {s["id"] for s in available_sources()}
        unknown = [s for s in req.sources if s not in allowed]
        if unknown:
            raise HTTPException(status_code=400, detail=f"unknown sources: {unknown}")
    state = await jobs.create_job(req)
    return CrawlJobCreated(job_id=state.job_id)


@app.get("/api/jobs/{job_id}", response_model=JobStatus)
async def get_job(job_id: str) -> JobStatus:
    state = await jobs.get_job(job_id)
    if not state:
        raise HTTPException(status_code=404, detail="job not found")
    return JobStatus(
        job_id=state.job_id,
        status=state.status,  # type: ignore[arg-type]
        created_at=state.created_at,
        started_at=state.started_at,
        finished_at=state.finished_at,
        total=state.total,
        done=state.done,
        created=state.created,
        skipped=state.skipped,
        failed=state.failed,
        translated=getattr(state, "translated", 0),
        stage=getattr(state, "stage", None),
        current_source=getattr(state, "current_source", None),
        current_title=getattr(state, "current_title", None),
        current_url=getattr(state, "current_url", None),
        last_error=state.last_error,
    )


@app.get("/api/jobs/{job_id}/log")
def get_job_log(job_id: str, tail: int = Query(default=200, ge=10, le=2000)) -> PlainTextResponse:
    path = settings.knowledge_dir / "jobs" / f"{job_id}.log"
    if not path.exists():
        raise HTTPException(status_code=404, detail="log not found")
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        text = "\n".join(lines[-tail:]) + "\n"
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    return PlainTextResponse(text, media_type="text/plain; charset=utf-8")


@app.get("/api/items")
def list_items(q: str | None = Query(default=None)) -> dict[str, object]:
    items = store.search_items(q)
    out = [
        ItemSummary(
            id=i.id,
            source=i.source,
            title=i.title,
            url=i.url,
            discovered_at=i.discovered_at,
            crawled_at=i.crawled_at,
            has_translation=i.has_translation,
        ).model_dump()
        for i in items
    ]
    return {"items": out}


@app.get("/api/items/{item_id}", response_model=ItemDetail)
def get_item(item_id: str) -> ItemDetail:
    raw = store.read_item_detail(item_id)
    if not raw:
        raise HTTPException(status_code=404, detail="item not found")

    images = []
    for name in raw.get("images", []) or []:
        # stored as filenames (or absolute paths in older records); normalize to served path
        fn = str(name).replace("\\", "/").rsplit("/", 1)[-1]
        images.append(f"/knowledge/items/{item_id}/assets/{fn}")

    return ItemDetail(
        id=str(raw.get("id") or item_id),
        source=str(raw.get("source") or ""),
        title=raw.get("title"),
        url=str(raw.get("url") or ""),
        discovered_at=_parse_dt(raw.get("discovered_at")),
        crawled_at=_parse_dt(raw.get("crawled_at")),
        has_translation=bool(raw.get("has_translation") or False),
        markdown=raw.get("markdown"),
        markdown_zh=raw.get("markdown_zh"),
        images=images,
    )


@app.get("/api/items/{item_id}/content")
def get_item_content(
    item_id: str,
    lang: Literal["en", "zh"] = Query(default="zh"),
) -> PlainTextResponse:
    item_dir = store.item_dir(item_id)
    path = item_dir / ("content.zh.md" if lang == "zh" else "content.en.md")
    if not path.exists():
        raise HTTPException(status_code=404, detail="content not found")
    return PlainTextResponse(path.read_text(encoding="utf-8"), media_type="text/plain; charset=utf-8")
