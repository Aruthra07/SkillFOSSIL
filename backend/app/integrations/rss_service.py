import calendar
import hashlib
import html
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Optional

import feedparser
import httpx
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


class RSSService:
    """Fetches and deduplicates verified heritage RSS/Atom feeds with publisher excerpts and authentic dates."""

    def sync_all_sources(self, db: Session) -> Dict[str, Any]:
        sources = db.query(RSSSource).filter(RSSSource.is_active.is_(True)).all()
        added_total = 0
        results: List[Dict[str, Any]] = []

        for src in sources:
            try:
                resp = httpx.get(
                    src.feed_url,
                    headers={"User-Agent": settings.NOMINATIM_USER_AGENT},
                    timeout=10.0,
                    follow_redirects=True,
                )
                resp.raise_for_status()
                parsed = feedparser.parse(resp.content)
                added_for_src = 0
                for entry in parsed.entries[:15]:
                    link = (entry.get("link") or "").strip()
                    title = _strip_html(entry.get("title") or "")
                    if not link or not link.startswith("http") or not title:
                        continue
                    summary_raw = _strip_html(entry.get("summary") or entry.get("description") or "")
                    excerpt = (summary_raw[:360] + "...") if len(summary_raw) > 360 else summary_raw
                    fingerprint = hashlib.sha256(f"{title.lower()}|{link}".encode("utf-8")).hexdigest()

                    existing = (
                        db.query(RSSArticle)
                        .filter((RSSArticle.canonical_url == link) | (RSSArticle.content_fingerprint == fingerprint))
                        .first()
                    )
                    if existing:
                        continue

                    pub_dt = _parse_entry_pub_date(entry)

                    image_url = ""
                    for enc in entry.get("enclosures", []):
                        if str(enc.get("type", "")).startswith("image"):
                            image_url = enc.get("href", "")
                            break
                    if not image_url:
                        for mt in entry.get("media_thumbnail", []) or []:
                            if mt.get("url"):
                                image_url = mt["url"]
                                break

                    region_tag = ""
                    for cand in ("India", "Tamil Nadu", "Kerala", "Asia", "UNESCO", "Europe", "Egypt", "Greece", "Rome"):
                        if cand.lower() in f"{title} {excerpt}".lower():
                            region_tag = cand
                            break

                    db.add(
                        RSSArticle(
                            rss_source_id=src.id,
                            canonical_url=link[:595],
                            content_fingerprint=fingerprint,
                            title=title[:315],
                            excerpt=excerpt,
                            author=(entry.get("author") or src.name)[:175],
                            image_url=image_url[:590],
                            category=src.category,
                            region_tag=region_tag,
                            published_at=pub_dt,
                        )
                    )
                    added_for_src += 1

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
                results.append({"source": src.name, "status": "success", "added": added_for_src})
            except Exception as exc:
                src.last_failed_at = datetime.now(timezone.utc)
                src.reliability_status = "Degraded"
                src.last_error = str(exc)[:400]
                db.add(
                    DataSyncLog(
                        source_name=src.name,
                        sync_type="rss",
                        status="failed",
                        records_processed=0,
                        message=str(exc)[:400],
                    )
                )
                results.append({"source": src.name, "status": "failed", "error": str(exc)[:180]})

        db.commit()
        return {"added_total": added_total, "sources": results}


rss_service = RSSService()
