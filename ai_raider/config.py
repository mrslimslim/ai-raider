from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "y", "on"}


def _env_csv(name: str, default_csv: str) -> list[str]:
    raw = os.getenv(name, default_csv)
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    return parts


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return int(raw.strip())
    except Exception:
        return default


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return float(raw.strip())
    except Exception:
        return default


@dataclass(frozen=True)
class Settings:
    knowledge_dir: Path
    sources: list[str]
    max_per_source: int
    translate: bool

    http_timeout_s: float
    http_retries: int
    http_retry_backoff_s: float
    http_trust_env: bool
    crawl_timeout_s: float
    translate_timeout_s: float
    translate_chunk_chars: int

    download_images: bool
    max_images: int
    image_timeout_s: float
    images_timeout_s: float
    image_max_bytes: int

    deepseek_token: str | None
    deepseek_base_url: str
    deepseek_model: str

    user_agent: str


def load_settings() -> Settings:
    load_dotenv(override=False)

    knowledge_dir = Path(os.getenv("AI_RAIDER_KNOWLEDGE_DIR", "knowledge")).resolve()
    sources = _env_csv(
        "AI_RAIDER_SOURCES",
        "github_trending,hackernoon_ai,anthropic_engineering",
    )
    max_per_source = int(os.getenv("AI_RAIDER_MAX_PER_SOURCE", "5"))
    translate = _env_bool("AI_RAIDER_TRANSLATE", True)

    http_timeout_s = _env_float("AI_RAIDER_HTTP_TIMEOUT_S", 30.0)
    http_retries = max(0, min(10, _env_int("AI_RAIDER_HTTP_RETRIES", 2)))
    http_retry_backoff_s = max(0.0, _env_float("AI_RAIDER_HTTP_RETRY_BACKOFF_S", 0.8))
    http_trust_env = _env_bool("AI_RAIDER_HTTP_TRUST_ENV", True)
    crawl_timeout_s = _env_float("AI_RAIDER_CRAWL_TIMEOUT_S", 60.0)
    translate_timeout_s = _env_float("AI_RAIDER_TRANSLATE_TIMEOUT_S", 120.0)
    translate_chunk_chars = _env_int("AI_RAIDER_TRANSLATE_CHUNK_CHARS", 6000)

    download_images = _env_bool("AI_RAIDER_DOWNLOAD_IMAGES", True)
    max_images = _env_int("AI_RAIDER_MAX_IMAGES", 6)
    image_timeout_s = _env_float("AI_RAIDER_IMAGE_TIMEOUT_S", 8.0)
    images_timeout_s = _env_float("AI_RAIDER_IMAGES_TIMEOUT_S", 25.0)
    image_max_bytes = _env_int("AI_RAIDER_IMAGE_MAX_BYTES", 8 * 1024 * 1024)

    deepseek_token = os.getenv("DEEPSEEK_TOKEN") or None
    deepseek_base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    deepseek_model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

    user_agent = os.getenv("AI_RAIDER_USER_AGENT", "ai-raider/0.1 (+local)")

    knowledge_dir.mkdir(parents=True, exist_ok=True)
    (knowledge_dir / "items").mkdir(parents=True, exist_ok=True)
    (knowledge_dir / "jobs").mkdir(parents=True, exist_ok=True)

    return Settings(
        knowledge_dir=knowledge_dir,
        sources=sources,
        max_per_source=max_per_source,
        translate=translate,
        http_timeout_s=http_timeout_s,
        http_retries=http_retries,
        http_retry_backoff_s=http_retry_backoff_s,
        http_trust_env=http_trust_env,
        crawl_timeout_s=crawl_timeout_s,
        translate_timeout_s=translate_timeout_s,
        translate_chunk_chars=translate_chunk_chars,
        download_images=download_images,
        max_images=max_images,
        image_timeout_s=image_timeout_s,
        images_timeout_s=images_timeout_s,
        image_max_bytes=image_max_bytes,
        deepseek_token=deepseek_token,
        deepseek_base_url=deepseek_base_url,
        deepseek_model=deepseek_model,
        user_agent=user_agent,
    )
