"""Curated image fetcher with allowlist, cache, timeout, and SVG fallback."""

from __future__ import annotations

import asyncio
import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ALLOWED_HOSTS = {
    "upload.wikimedia.org",
    "images-assets.nasa.gov",
    "images.pexels.com",
}

DEFAULT_SOURCES = ("wikimedia", "nasa", "pexels")

FALLBACK_SVG_DATA_URI = (
    "data:image/svg+xml;utf8,"
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 320 200'>"
    "<rect width='320' height='200' rx='16' fill='%23eef2ff'/>"
    "<circle cx='90' cy='80' r='28' fill='%23c7d2fe'/>"
    "<path d='M40 165 L125 105 L185 145 L230 115 L280 165 Z' fill='%23818cf8'/>"
    "</svg>"
)

_MEMORY_CACHE: dict[str, dict[str, Any]] = {}
_HTML_TAG_RE = re.compile(r"<[^>]+>")


def clear_cache() -> None:
    """Clear the in-memory image cache (used by tests)."""
    _MEMORY_CACHE.clear()


def _cache_file_path() -> Path:
    configured = os.environ.get("IMAGE_CACHE_FILE", "backend/images/cache.json")
    path = Path(configured)
    if path.is_absolute() or path.parent.exists():
        return path
    # Support running from backend/ where "backend/images/cache.json" is relative to repo root
    local_default = Path(__file__).resolve().parent / "cache.json"
    if configured == "backend/images/cache.json":
        return local_default
    return path


def _load_file_cache() -> dict[str, dict[str, Any]]:
    path = _cache_file_path()
    try:
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def _save_file_cache(key: str, entry: dict[str, Any]) -> None:
    path = _cache_file_path()
    try:
        data = _load_file_cache()
        data[key] = entry
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except Exception:
        pass


def _is_allowed_url(url: str | None) -> bool:
    if not url or not isinstance(url, str):
        return False
    try:
        parsed = urllib.parse.urlparse(url)
    except Exception:
        return False
    return parsed.scheme == "https" and (parsed.hostname or "").lower() in ALLOWED_HOSTS


def _clean_author(raw: str | None, fallback_name: str) -> str:
    if not raw:
        return fallback_name
    text = _HTML_TAG_RE.sub("", str(raw)).strip()
    text = " ".join(text.split())
    if not text:
        return fallback_name
    return text[:40]


def _http_get_json(url: str, headers: dict[str, str], timeout_s: float) -> dict[str, Any]:
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=max(0.1, timeout_s)) as resp:
        if getattr(resp, "status", 200) >= 400:
            raise RuntimeError(f"HTTP {resp.status}")
        return json.loads(resp.read().decode("utf-8"))


async def _fetch_json(url: str, headers: dict[str, str], timeout_s: float) -> dict[str, Any]:
    return await asyncio.to_thread(_http_get_json, url, headers, timeout_s)


async def _search_wikimedia(query: str, timeout_s: float) -> dict[str, Any] | None:
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "generator": "search",
            "gsrnamespace": "6",
            "gsrsearch": query,
            "gsrlimit": "5",
            "prop": "imageinfo",
            "iiprop": "url|extmetadata",
            "iiurlwidth": "800",
            "format": "json",
        }
    )
    url = f"https://commons.wikimedia.org/w/api.php?{params}"
    headers = {"User-Agent": "KidsCreativityCardEngine/1.0"}
    data = await _fetch_json(url, headers, timeout_s)
    pages = (data.get("query") or {}).get("pages") or {}
    for page in pages.values():
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        img_url = info.get("thumburl") or info.get("url")
        if not _is_allowed_url(img_url):
            continue
        artist_raw = ((info.get("extmetadata") or {}).get("Artist") or {}).get("value")
        author = _clean_author(artist_raw, "Wikimedia")
        return {
            "url": img_url,
            "credit": f"Photo: {author}, Wikimedia Commons",
            "alt": query,
            "source": "wikimedia",
            "is_fallback": False,
        }
    return None


async def _search_nasa(query: str, timeout_s: float) -> dict[str, Any] | None:
    params = urllib.parse.urlencode(
        {"q": query, "media_type": "image", "page_size": "5"}
    )
    url = f"https://images-api.nasa.gov/search?{params}"
    data = await _fetch_json(url, {"User-Agent": "KidsCreativityCardEngine/1.0"}, timeout_s)
    items = (data.get("collection") or {}).get("items") or []
    for item in items:
        links = item.get("links") or []
        img_url = None
        for link in links:
            href = link.get("href")
            if _is_allowed_url(href):
                img_url = href
                break
        if not img_url:
            continue
        meta = (item.get("data") or [{}])[0]
        author = _clean_author(meta.get("photographer") or meta.get("center"), "NASA")
        return {
            "url": img_url,
            "credit": f"Photo: {author}, NASA",
            "alt": query,
            "source": "nasa",
            "is_fallback": False,
        }
    return None


async def _search_pexels(query: str, timeout_s: float) -> dict[str, Any] | None:
    api_key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not api_key:
        return None
    params = urllib.parse.urlencode({"query": query, "per_page": "5"})
    url = f"https://api.pexels.com/v1/search?{params}"
    headers = {"Authorization": api_key, "User-Agent": "KidsCreativityCardEngine/1.0"}
    data = await _fetch_json(url, headers, timeout_s)
    for photo in data.get("photos") or []:
        src = photo.get("src") or {}
        img_url = src.get("medium") or src.get("large") or src.get("original")
        if not _is_allowed_url(img_url):
            continue
        author = _clean_author(photo.get("photographer"), "Pexels")
        return {
            "url": img_url,
            "credit": f"Photo: {author}, Pexels",
            "alt": query,
            "source": "pexels",
            "is_fallback": False,
        }
    return None


_SEARCHERS = {
    "wikimedia": _search_wikimedia,
    "nasa": _search_nasa,
    "pexels": _search_pexels,
}


def _fallback_result(query: str) -> dict[str, Any]:
    return {
        "url": FALLBACK_SVG_DATA_URI,
        "credit": "Illustration: Card Engine",
        "alt": query or "Card illustration",
        "source": "fallback",
        "is_fallback": True,
    }


async def _lookup_network(query: str, source: str | None, timeout_s: float) -> dict[str, Any] | None:
    order = list(DEFAULT_SOURCES)
    if source in _SEARCHERS:
        order = [source] + [s for s in order if s != source]

    for src in order:
        try:
            result = await _SEARCHERS[src](query, timeout_s)
            if result is not None:
                return result
        except Exception:
            continue
    return None


async def get_image(
    query: str,
    source: str | None = None,
    timeout_s: float | None = None,
) -> dict[str, Any]:
    """Never raises. Always returns within timeout_s."""
    effective_timeout = (
        float(timeout_s)
        if timeout_s is not None
        else float(os.environ.get("IMAGE_TIMEOUT_S", "4"))
    )
    key = (query or "").strip().lower()
    if not key:
        return _fallback_result(query)

    # 1. In-memory cache
    cached = _MEMORY_CACHE.get(key)
    if cached and _is_allowed_url(cached.get("url")):
        return {**cached, "source": "cache", "is_fallback": False}

    # 2. File cache
    file_cache = _load_file_cache()
    file_entry = file_cache.get(key)
    if isinstance(file_entry, dict) and _is_allowed_url(file_entry.get("url")):
        _MEMORY_CACHE[key] = file_entry
        return {**file_entry, "source": "cache", "is_fallback": False}

    # 3. Network lookup bounded by effective_timeout
    try:
        result = await asyncio.wait_for(
            _lookup_network(query, source, effective_timeout),
            timeout=effective_timeout,
        )
    except Exception:
        result = None

    if result and _is_allowed_url(result.get("url")):
        cache_record = {
            "url": result["url"],
            "credit": result["credit"],
            "alt": result["alt"],
            "source": result["source"],
        }
        _MEMORY_CACHE[key] = cache_record
        _save_file_cache(key, cache_record)
        return result

    return _fallback_result(query)

