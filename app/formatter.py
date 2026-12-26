from datetime import tzinfo

from app.models import Article

TELEGRAM_MESSAGE_LIMIT = 4096


def _message_length(value: str) -> int:
    return len(value.encode("utf-16-le")) // 2


def _format_article(
    article: Article, local_timezone: tzinfo, timezone_label: str
) -> str:
    local_date = article.published_at.astimezone(local_timezone)
    date_text = f"{local_date:%d.%m.%Y %H:%M} ({timezone_label})"
    prefix = (
        f"Заголовок: {article.title}\n"
        f"Дата публикации: {date_text}\n"
        "Краткий текст: "
    )
    suffix = f"\nСсылка: {article.url}"
    available_summary_length = (
        TELEGRAM_MESSAGE_LIMIT - _message_length(prefix) - _message_length(suffix)
    )
    if available_summary_length < 0:
        raise ValueError(
            f"Article title or URL is too long to fit Telegram's message limit: "
            f"{article.article_id}"
        )
    summary = article.summary
    if _message_length(summary) > available_summary_length:
        if available_summary_length >= 1:
            target_length = available_summary_length - 1
            summary_parts: list[str] = []
            used_length = 0
            for character in summary:
                character_length = _message_length(character)
                if used_length + character_length > target_length:
                    break
                summary_parts.append(character)
                used_length += character_length
            summary = "".join(summary_parts).rstrip() + "…"
        else:
            summary = ""
    return f"{prefix}{summary}{suffix}"


def format_digest(
    articles: list[Article],
    local_timezone: tzinfo,
    timezone_label: str,
) -> list[str]:
    if not articles:
        return []

    messages: list[str] = []
    current_parts: list[str] = []
    current_length = 0
    for article in articles:
        rendered = _format_article(article, local_timezone, timezone_label)
        separator_length = _message_length("\n\n") if current_parts else 0
        rendered_length = _message_length(rendered)
        if (
            current_parts
            and current_length + separator_length + rendered_length
            > TELEGRAM_MESSAGE_LIMIT
        ):
            messages.append("\n\n".join(current_parts))
            current_parts = []
            current_length = 0
            separator_length = 0
        current_parts.append(rendered)
        current_length += separator_length + rendered_length

    if current_parts:
        messages.append("\n\n".join(current_parts))
    return messages
