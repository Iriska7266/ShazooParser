from datetime import datetime, timedelta, timezone

from app.formatter import TELEGRAM_MESSAGE_LIMIT, format_digest
from app.models import Article


def _telegram_length(value: str) -> int:
    return len(value.encode("utf-16-le")) // 2


def _article(article_id: str, summary: str = "Short summary") -> Article:
    return Article(
        article_id=article_id,
        title=f"Title {article_id}",
        url=f"https://example.com/{article_id}",
        published_at=datetime(2026, 12, 26, 15, tzinfo=timezone.utc),
        summary=summary,
    )


def test_format_digest_uses_utc_plus_five_and_empty_list() -> None:
    local_timezone = timezone(timedelta(hours=5), name="UTC+05:00")

    assert format_digest([], local_timezone, "UTC+05:00") == []
    messages = format_digest([_article("1")], local_timezone, "UTC+05:00")

    assert len(messages) == 1
    assert "Дата публикации: 26.12.2026 20:00 (UTC+05:00)" in messages[0]
    assert "Краткий текст: Short summary" in messages[0]


def test_format_digest_splits_messages_without_splitting_articles() -> None:
    articles = [_article(str(index), "x" * 2500) for index in range(2)]

    messages = format_digest(
        articles, timezone.utc, "UTC+00:00"
    )

    assert len(messages) == 2
    assert all(_telegram_length(message) <= TELEGRAM_MESSAGE_LIMIT for message in messages)
    assert all(message.count("Заголовок:") == 1 for message in messages)


def test_long_summary_is_truncated_to_telegram_limit() -> None:
    messages = format_digest(
        [_article("1", "x" * (TELEGRAM_MESSAGE_LIMIT * 2))],
        timezone.utc,
        "UTC+00:00",
    )

    assert len(messages) == 1
    assert _telegram_length(messages[0]) <= TELEGRAM_MESSAGE_LIMIT
    assert messages[0].endswith("Ссылка: https://example.com/1")


def test_emoji_summary_respects_telegram_utf16_message_limit() -> None:
    messages = format_digest(
        [_article("1", "😀" * TELEGRAM_MESSAGE_LIMIT)],
        timezone.utc,
        "UTC+00:00",
    )

    assert len(messages) == 1
    assert _telegram_length(messages[0]) <= TELEGRAM_MESSAGE_LIMIT
