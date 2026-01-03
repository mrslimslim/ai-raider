from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime
from datetime import timezone
from pathlib import Path
from threading import Lock
from typing import Any, Iterable
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .dates import utc_now


def item_id_from_url(url: str) -> str:
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]


_TRACKING_QUERY_KEYS = {
    "fbclid",
    "gclid",
    "igshid",
    "mc_cid",
    "mc_eid",
    "mkt_tok",
    "ref",
    "ref_src",
    "spm",
}


def normalize_url(url: str) -> str:
    """
    Normalize URLs for dedupe/cache purposes:
    - lowercases scheme/host
    - removes fragments
    - strips common tracking query params (utm_*, fbclid, gclid, ...)
    - host-specific cleanup (Hackernoon: drop `source=rss`)
    - sorts query params for stability
    - removes trailing slash (except root)
    """
    raw = (url or "").strip()
    if not raw:
        return raw

    try:
        parts = urlsplit(raw)
    except Exception:
        return raw

    scheme = (parts.scheme or "").lower()
    netloc = (parts.netloc or "").lower()
    path = parts.path or "/"

    # drop default ports
    if scheme == "http" and netloc.endswith(":80"):
        netloc = netloc[:-3]
    if scheme == "https" and netloc.endswith(":443"):
        netloc = netloc[:-4]

    # normalize path
    if path != "/" and path.endswith("/"):
        path = path[:-1]

    # normalize query
    cleaned: list[tuple[str, str]] = []
    for k, v in parse_qsl(parts.query or "", keep_blank_values=True):
        key = k.strip()
        key_lower = key.lower()
        if not key:
            continue
        if key_lower.startswith("utm_"):
            continue
        if key_lower in _TRACKING_QUERY_KEYS:
            continue
        if netloc.endswith("hackernoon.com") and key_lower == "source":
            continue
        cleaned.append((key, v))

    cleaned.sort(key=lambda kv: (kv[0].lower(), kv[1]))
    query = urlencode(cleaned, doseq=True)

    return urlunsplit((scheme, netloc, path, query, ""))


def _atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    os.replace(tmp, path)


def _atomic_write_json(path: Path, data: Any) -> None:
    _atomic_write_text(path, json.dumps(data, ensure_ascii=False, indent=2))


@dataclass(frozen=True)
class StoredItem:
    id: str
    source: str
    title: str | None
    url: str
    discovered_at: datetime | None
    crawled_at: datetime | None
    has_translation: bool


class KnowledgeStore:
    def __init__(self, knowledge_dir: Path):
        self.knowledge_dir = knowledge_dir
        self.items_dir = knowledge_dir / "items"
        self.items_dir.mkdir(parents=True, exist_ok=True)

        self._index_lock = Lock()
        self._url_index_path = knowledge_dir / "url_index.json"
        self._url_index: dict[str, str] = {}
        self._load_url_index()
        self._seed_url_index_from_items()

    def _load_url_index(self) -> None:
        if not self._url_index_path.exists():
            return
        try:
            data = json.loads(self._url_index_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                self._url_index = {str(k): str(v) for k, v in data.items() if k and v}
        except Exception:
            self._url_index = {}

    def _persist_url_index(self) -> None:
        _atomic_write_json(self._url_index_path, self._url_index)

    def _seed_url_index_from_items(self) -> None:
        changed = False
        for it in self.list_items():
            norm = normalize_url(it.url)
            if not norm:
                continue
            if self._url_index.get(norm) != it.id:
                self._url_index[norm] = it.id
                changed = True
        if changed:
            self._persist_url_index()

    def resolve_item_id(self, url: str) -> str | None:
        norm = normalize_url(url)
        if not norm:
            return None
        with self._index_lock:
            return self._url_index.get(norm)

    def index_urls(self, *, urls: Iterable[str], item_id: str) -> None:
        if not item_id:
            return
        changed = False
        with self._index_lock:
            for u in urls:
                norm = normalize_url(u)
                if not norm:
                    continue
                if self._url_index.get(norm) != item_id:
                    self._url_index[norm] = item_id
                    changed = True
            if changed:
                self._persist_url_index()

    def item_dir(self, item_id: str) -> Path:
        return self.items_dir / item_id

    def exists(self, item_id: str) -> bool:
        return (self.item_dir(item_id) / "meta.json").exists()

    def list_items(self) -> list[StoredItem]:
        items: list[StoredItem] = []
        if not self.items_dir.exists():
            return items

        for p in self.items_dir.iterdir():
            if not p.is_dir():
                continue
            meta_path = p / "meta.json"
            if not meta_path.exists():
                continue
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                items.append(
                    StoredItem(
                        id=str(meta.get("id") or p.name),
                        source=str(meta.get("source") or ""),
                        title=meta.get("title"),
                        url=str(meta.get("url") or ""),
                        discovered_at=_parse_dt(meta.get("discovered_at")),
                        crawled_at=_parse_dt(meta.get("crawled_at")),
                        has_translation=bool(meta.get("has_translation") or False),
                    )
                )
            except Exception:
                continue

        items.sort(key=lambda x: _dt_sort_key(x.crawled_at or x.discovered_at), reverse=True)
        return items

    def search_items(self, q: str | None) -> list[StoredItem]:
        q = (q or "").strip()
        if not q:
            return self.list_items()

        q_lower = q.lower()
        matched: list[StoredItem] = []
        for it in self.list_items():
            hay = " ".join([it.title or "", it.url, it.source]).lower()
            if q_lower in hay:
                matched.append(it)
                continue

            # Also search content files if present (best-effort)
            item_dir = self.item_dir(it.id)
            for fn in ["content.zh.md", "content.en.md"]:
                p = item_dir / fn
                if p.exists():
                    try:
                        if q_lower in p.read_text(encoding="utf-8").lower():
                            matched.append(it)
                            break
                    except Exception:
                        pass
        return matched

    def read_item_detail(self, item_id: str) -> dict[str, Any] | None:
        item_dir = self.item_dir(item_id)
        meta_path = item_dir / "meta.json"
        if not meta_path.exists():
            return None

        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        en_path = item_dir / "content.en.md"
        zh_path = item_dir / "content.zh.md"
        meta["markdown"] = en_path.read_text(encoding="utf-8") if en_path.exists() else None
        meta["markdown_zh"] = zh_path.read_text(encoding="utf-8") if zh_path.exists() else None
        meta["images"] = [p.name for p in (item_dir / "assets").glob("*") if p.is_file()]
        return meta

    def read_meta(self, item_id: str) -> dict[str, Any] | None:
        item_dir = self.item_dir(item_id)
        meta_path = item_dir / "meta.json"
        if not meta_path.exists():
            return None
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if isinstance(meta, dict):
                return meta
            return None
        except Exception:
            return None

    def write_item(
        self,
        *,
        item_id: str,
        source: str,
        url: str,
        title: str | None,
        discovered_at: datetime | None,
        crawled_at: datetime | None,
        markdown_en: str,
        markdown_zh: str | None,
        image_files: Iterable[Path] = (),
        fetch_url: str | None = None,
        fetch_strategy: str | None = None,
    ) -> None:
        item_dir = self.item_dir(item_id)
        item_dir.mkdir(parents=True, exist_ok=True)

        _atomic_write_text(item_dir / "content.en.md", markdown_en)
        has_translation = False
        if markdown_zh:
            _atomic_write_text(item_dir / "content.zh.md", markdown_zh)
            has_translation = True

        assets_dir = item_dir / "assets"
        assets_dir.mkdir(parents=True, exist_ok=True)
        for img in image_files:
            if not img.exists():
                continue
            target = assets_dir / img.name
            if img.resolve() != target.resolve():
                target.write_bytes(img.read_bytes())

        meta = {
            "id": item_id,
            "source": source,
            "title": title,
            "url": url,
            "discovered_at": _dt_to_iso(discovered_at),
            "crawled_at": _dt_to_iso(crawled_at),
            "has_translation": has_translation,
        }
        if fetch_url:
            meta["fetch_url"] = fetch_url
        if fetch_strategy:
            meta["fetch_strategy"] = fetch_strategy
        _atomic_write_json(item_dir / "meta.json", meta)
        self.index_urls(urls=[url], item_id=item_id)

    def write_translation(self, *, item_id: str, markdown_zh: str) -> None:
        item_dir = self.item_dir(item_id)
        meta_path = item_dir / "meta.json"
        if not meta_path.exists():
            raise FileNotFoundError(f"item not found: {item_id}")

        _atomic_write_text(item_dir / "content.zh.md", markdown_zh)
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["has_translation"] = True
        _atomic_write_json(meta_path, meta)

    def read_markdown_en(self, item_id: str) -> str | None:
        item_dir = self.item_dir(item_id)
        path = item_dir / "content.en.md"
        if not path.exists():
            return None
        try:
            return path.read_text(encoding="utf-8")
        except Exception:
            return None

    def has_translation(self, item_id: str) -> bool:
        item_dir = self.item_dir(item_id)
        zh_path = item_dir / "content.zh.md"
        if zh_path.exists():
            return True
        meta_path = item_dir / "meta.json"
        if not meta_path.exists():
            return False
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            return bool(meta.get("has_translation") or False)
        except Exception:
            return False


def _dt_to_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.isoformat()
    return dt.isoformat()


def _parse_dt(raw: Any) -> datetime | None:
    if not raw:
        return None
    if isinstance(raw, datetime):
        return raw
    if isinstance(raw, str):
        try:
            return datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except Exception:
            return None
    return None


def _dt_sort_key(dt: datetime | None) -> float:
    if dt is None:
        return 0.0
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.timestamp()
