import asyncio
import logging
import urllib.error
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser

import feedparser

from app.models import Article

logger = logging.getLogger(__name__)
FEED_TIMEOUT_SECONDS = 20
USER_AGENT = "ShazooNewsDigest/1.0 (+https://shazoo.ru)"
UTC = timezone.utc


class FeedError(Exception):
    """Raised when the feed cannot be fetched or parsed."""


class _SummaryParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._ignored_tags: list[str] = []
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in {"a", "script", "style"}:
            self._ignored_tags.append(tag.lower())

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self._ignored_tags:
            index = len(self._ignored_tags) - 1 - self._ignored_tags[::-1].index(tag)
            del self._ignored_tags[index:]

    def handle_data(self, data: str) -> None:
        if not self._ignored_tags:
            self._parts.append(data)


def _clean_summary(value: str) -> str:
    parser = _SummaryParser()
    parser.feed(value)
    parser.close()
    return " ".join(" ".join(parser._parts).split())


def _parse_published(entry: dict) -> datetime | None:
    for field in ("published", "updated"):
        raw_value = entry.get(field)
        if raw_value:
            try:
                parsed = datetime.fromisoformat(
                    str(raw_value).strip().replace("Z", "+00:00")
                )
            except ValueError:
                parsed = None
            if parsed is not None:
                if parsed.tzinfo is None:
                    logger.warning("Feed entry has a timezone-naive %s date.", field)
                    parsed = parsed.replace(tzinfo=UTC)
                return parsed.astimezone(UTC)

        parsed_tuple = entry.get(f"{field}_parsed")
        if parsed_tuple:
            try:
                return datetime(
                    *parsed_tuple[:6], tzinfo=UTC
                )
            except (TypeError, ValueError):
                logger.warning("Feed entry has an invalid %s date.", field)
    return None


def parse_feed(xml_data: bytes) -> list[Article]:
    parsed_feed = feedparser.parse(xml_data)
    if parsed_feed.bozo:
        raise FeedError(f"Feed XML is invalid: {parsed_feed.bozo_exception}")

    articles: list[Article] = []
    for entry in parsed_feed.entries:
        article_id = str(entry.get("id") or entry.get("link") or "").strip()
        title = str(entry.get("title") or "").strip()
        url = str(entry.get("link") or "").strip()
        published_at = _parse_published(entry)
        content = entry.get("content") or []
        content_html = str(content[0].get("value", "")) if content else ""
        if not content_html:
            content_html = str(entry.get("summary") or "")
        summary = _clean_summary(content_html)

        if not article_id or not title or not url or published_at is None:
            logger.warning(
                "Skipping feed entry with missing ID, title, URL, or publication date."
            )
            continue

        articles.append(
            Article(
                article_id=article_id,
                title=title,
                url=url,
                published_at=published_at,
                summary=summary,
            )
        )
    return articles


def _fetch_feed_sync(feed_url: str) -> bytes:
    request = urllib.request.Request(
        feed_url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/atom+xml, application/rss+xml, application/xml",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=FEED_TIMEOUT_SECONDS) as response:
            return response.read()
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise FeedError(f"Could not fetch feed: {exc}") from exc


async def fetch_articles(feed_url: str) -> list[Article]:
    xml_data = await asyncio.to_thread(_fetch_feed_sync, feed_url)
    return parse_feed(xml_data)
