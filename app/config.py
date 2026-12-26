import os
import re
from dataclasses import dataclass
from datetime import timedelta, timezone, tzinfo
from pathlib import Path

from dotenv import load_dotenv


class ConfigurationError(ValueError):
    """Raised when required application settings are invalid."""


@dataclass(frozen=True, slots=True)
class Settings:
    telegram_bot_token: str
    telegram_chat_id: str
    feed_url: str
    update_interval_minutes: int
    database_path: Path
    local_timezone: tzinfo
    timezone_label: str

    @classmethod
    def from_env(cls, env_file: str | Path = ".env") -> "Settings":
        load_dotenv(dotenv_path=env_file)

        token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
        if not token:
            raise ConfigurationError("TELEGRAM_BOT_TOKEN is required.")
        if not chat_id:
            raise ConfigurationError("TELEGRAM_CHAT_ID is required.")

        feed_url = os.getenv("FEED_URL", "https://shazoo.ru/feed/rss").strip()
        if not feed_url.startswith(("http://", "https://")):
            raise ConfigurationError("FEED_URL must be an HTTP(S) URL.")

        interval_value = os.getenv("UPDATE_INTERVAL_MINUTES", "120").strip()
        try:
            interval = int(interval_value)
        except ValueError as exc:
            raise ConfigurationError(
                "UPDATE_INTERVAL_MINUTES must be a positive integer."
            ) from exc
        if interval <= 0:
            raise ConfigurationError(
                "UPDATE_INTERVAL_MINUTES must be a positive integer."
            )

        timezone_value = os.getenv("TIMEZONE_OFFSET", "+05:00").strip()
        timezone_match = re.fullmatch(r"([+-])(\d{2}):(\d{2})", timezone_value)
        if timezone_match is None:
            raise ConfigurationError(
                "TIMEZONE_OFFSET must use the ±HH:MM format, for example +05:00."
            )
        sign = 1 if timezone_match.group(1) == "+" else -1
        hours = int(timezone_match.group(2))
        minutes = int(timezone_match.group(3))
        if hours > 14 or minutes > 59 or (hours == 14 and minutes != 0):
            raise ConfigurationError(
                "TIMEZONE_OFFSET must be between -14:00 and +14:00."
            )
        offset = timedelta(hours=hours, minutes=minutes) * sign
        timezone_label = f"UTC{timezone_value}"

        database_path = Path(os.getenv("DATABASE_PATH", "data/shazoo.db"))
        if not database_path.is_absolute():
            database_path = Path.cwd() / database_path

        return cls(
            telegram_bot_token=token,
            telegram_chat_id=chat_id,
            feed_url=feed_url,
            update_interval_minutes=interval,
            database_path=database_path,
            local_timezone=timezone(offset, name=timezone_label),
            timezone_label=timezone_label,
        )
