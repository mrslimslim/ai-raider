from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


SourceId = Literal[
    "github_trending",
    "hackernoon_ai",
    "anthropic_engineering",
]


class SourceInfo(BaseModel):
    id: str
    name: str
    enabled_by_default: bool = True


class CrawlRequest(BaseModel):
    sources: list[str] | None = None
    limit_per_source: int = Field(default=5, ge=1, le=50)
    translate: bool = True
    force: bool = False


class CrawlJobCreated(BaseModel):
    job_id: str


class JobStatus(BaseModel):
    job_id: str
    status: Literal["queued", "running", "completed", "failed"]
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


class ItemSummary(BaseModel):
    id: str
    source: str
    title: str | None = None
    url: str
    discovered_at: datetime | None = None
    crawled_at: datetime | None = None
    has_translation: bool = False


class ItemDetail(BaseModel):
    id: str
    source: str
    title: str | None = None
    url: str
    discovered_at: datetime | None = None
    crawled_at: datetime | None = None

    has_translation: bool = False
    markdown: str | None = None
    markdown_zh: str | None = None
    images: list[str] = Field(default_factory=list)
