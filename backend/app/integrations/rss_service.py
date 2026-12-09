import calendar
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import html
import logging
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urljoin

import feedparser
import httpx
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.editorial import DataSyncLog, RSSArticle, RSSSource


def _strip_html(text: str) -> str:
    no_tags = re.sub(r"<[^>]+>", " ", text or "")
    unescaped = html.unescape(no_tags).replace("\xa0", " ")
    return re.sub(r"\s+", " ", unescaped).strip()


def _parse_entry_pub_date(entry: Any) -> Optional[datetime]:
    """Extract genuine publication date from feed entry; never fabricates current time."""
    for field in ("published_parsed", "updated_parsed"):
        parsed_struct = entry.get(field)
        if parsed_struct:
            try:
                return datetime.fromtimestamp(calendar.timegm(parsed_struct), tz=timezone.utc)
            except Exception:
                pass
    for field in ("published", "updated"):
        raw = entry.get(field)
        if raw:
            try:
                dt = parsedate_to_datetime(raw)
                return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
            except Exception:
                pass
    return None


def _extract_entry_image(entry: Any) -> str:
    for enc in entry.get("enclosures", []) or []:
        if str(enc.get("type", "")).startswith("image") and enc.get("href"):
            return str(enc["href"])
    for mt in entry.get("media_thumbnail", []) or []:
        if mt.get("url"):
            return str(mt["url"])
    for mc in entry.get("media_content", []) or []:
        if mc.get("url") and str(mc.get("medium", "image")).startswith("image"):
            return str(mc["url"])
    raw_html = entry.get("summary") or entry.get("description") or ""
    if not raw_html and entry.get("content"):
        raw_html = (entry["content"][0] or {}).get("value", "")
    m = re.search(r'<img[^>]+src=["\'](https?://[^"\']+)["\']', raw_html, re.IGNORECASE)
    return m.group(1) if m else ""


def _fetch_single_feed(src_id: str, feed_url: str) -> Tuple[str, Optional[bytes], Optional[str]]:
    """Fetch a single RSS/Atom feed with fallback browser User-Agent on 403."""
    ua = settings.NOMINATIM_USER_AGENT or "TheLivingHeritageArchive/1.0"
    accept_hdr = "application/rss+xml, application/atom+xml, application/xml, text/xml;q=0.9, */*;q=0.8"
    headers_list = [
        {"User-Agent": ua, "Accept": accept_hdr},
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36",
            "Accept": accept_hdr,
        },
    ]
    last_err: Optional[str] = None
    for idx, hdrs in enumerate(headers_list):
        try:
            resp = httpx.get(feed_url, headers=hdrs, timeout=5.0, follow_redirects=True)
            if resp.status_code == 403 and idx == 0:
                last_err = f"403 Forbidden for {feed_url}"
                continue
            resp.raise_for_status()
            return src_id, resp.content, None
        except Exception as exc:
            last_err = str(exc)
            if idx == 0 and "403" in last_err:
                continue
            break
    return src_id, None, last_err or "Unknown feed fetch error"


logger = logging.getLogger("skillfossil.rss")


class RSSService:
    """Fetches and deduplicates verified heritage RSS/Atom feeds with publisher excerpts and authentic dates."""

    def sync_all_sources(self, db: Session) -> Dict[str, Any]:
        sources = db.query(RSSSource).filter(RSSSource.is_active.is_(True)).all()
        if not sources:
            return {"added_total": 0, "sources": []}

        # Fetch external feeds BEFORE loading DB deduplication snapshot so concurrent syncs never hold stale sets
        source_specs = [(s.id, s.feed_url) for s in sources]
        fetched_map: Dict[str, Tuple[Optional[bytes], Optional[str]]] = {}
        with ThreadPoolExecutor(max_workers=min(8, len(source_specs))) as pool:
            futures = [pool.submit(_fetch_single_feed, sid, furl) for sid, furl in source_specs]
            for fut in as_completed(futures):
                sid, payload, err = fut.result()
                fetched_map[sid] = (payload, err)

        seen_urls = {r[0] for r in db.query(RSSArticle.canonical_url).all() if r[0]}
        seen_fps = {r[0] for r in db.query(RSSArticle.content_fingerprint).all() if r[0]}

        added_total = 0
        results: List[Dict[str, Any]] = []

        for src in sources:
            payload, fetch_err = fetched_map.get(src.id, (None, "No feed response"))
            if fetch_err or not payload:
                src.last_failed_at = datetime.now(timezone.utc)
                src.reliability_status = "Degraded"
                src.last_error = (fetch_err or "Feed empty")[:400]
                db.add(
                    DataSyncLog(
                        source_name=src.name,
                        sync_type="rss",
                        status="failed",
                        records_processed=0,
                        message=src.last_error,
                    )
                )
                db.commit()
                results.append({"source": src.name, "status": "failed", "error": src.last_error[:180]})
                continue

            try:
                parsed = feedparser.parse(payload)
                if getattr(parsed, "bozo", False) and not getattr(parsed, "entries", []):
                    raise ValueError(f"Malformed XML feed: {getattr(parsed, 'bozo_exception', 'parse error')}")

                added_for_src = 0
                base_url = src.site_url or src.feed_url
                for entry in (parsed.entries or [])[:15]:
                    raw_link = (entry.get("link") or "").strip()
                    link = urljoin(base_url, raw_link) if raw_link else ""
                    title = _strip_html(entry.get("title") or "")
                    if not link or not link.startswith("http") or not title:
                        continue

                    summary_html = entry.get("summary") or entry.get("description") or ""
                    if not summary_html and entry.get("content"):
                        summary_html = (entry["content"][0] or {}).get("value", "")
                    summary_raw = _strip_html(summary_html)
                    excerpt = (summary_raw[:360] + "...") if len(summary_raw) > 360 else summary_raw
                    fingerprint = hashlib.sha256(f"{title.lower()}|{link}".encode("utf-8")).hexdigest()
                    canon = link[:595]

                    if canon in seen_urls or fingerprint in seen_fps:
                        continue

                    seen_urls.add(canon)
                    seen_fps.add(fingerprint)

                    pub_dt = _parse_entry_pub_date(entry)
                    image_url = _extract_entry_image(entry)

                    region_tag = ""
                    hay = f"{title} {excerpt}".lower()
                    for cand in ("India", "Tamil Nadu", "Kerala", "Asia", "UNESCO", "Europe", "Egypt", "Greece", "Rome"):
                        if cand.lower() in hay:
                            region_tag = cand
                            break

                    try:
                        with db.begin_nested():
                            db.add(
                                RSSArticle(
                                    rss_source_id=src.id,
                                    canonical_url=canon,
                                    content_fingerprint=fingerprint,
                                    title=title[:315],
                                    excerpt=excerpt,
                                    author=_strip_html(entry.get("author") or src.name)[:175],
                                    image_url=image_url[:590],
                                    category=src.category,
                                    region_tag=region_tag,
                                    published_at=pub_dt,
                                )
                            )
                            db.flush()
                        added_for_src += 1
                    except IntegrityError:
                        # Concurrent or duplicate canonical_url / fingerprint; skip cleanly without aborting feed sync
                        continue

                src.last_fetched_at = datetime.now(timezone.utc)
                src.reliability_status = "Active"
                src.last_error = ""
                added_total += added_for_src
                db.add(
                    DataSyncLog(
                        source_name=src.name,
                        sync_type="rss",
                        status="success",
                        records_processed=added_for_src,
                        message=f"Fetched {len(parsed.entries)} entries, stored {added_for_src} new excerpts",
                    )
                )
                db.commit()
                results.append({"source": src.name, "status": "success", "added": added_for_src})
            except Exception as exc:
                logger.exception("RSS source sync failed for source=%s", src.name)
                db.rollback()
                src = db.query(RSSSource).filter(RSSSource.id == src.id).first() or src
                src.last_failed_at = datetime.now(timezone.utc)
                src.reliability_status = "Degraded"
                safe_err = f"Temporary sync error ({type(exc).__name__})"
                src.last_error = safe_err
                db.add(
                    DataSyncLog(
                        source_name=src.name,
                        sync_type="rss",
                        status="failed",
                        records_processed=0,
                        message=safe_err,
                    )
                )
                db.commit()
                results.append({"source": src.name, "status": "failed", "error": safe_err})

        return {"added_total": added_total, "sources": results}


rss_service = RSSService()
