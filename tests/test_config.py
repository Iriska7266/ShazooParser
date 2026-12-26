from datetime import timedelta

import pytest

from app.config import ConfigurationError, Settings


def test_settings_configure_local_utc_plus_five(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "test-chat")
    monkeypatch.setenv("TIMEZONE_OFFSET", "+05:00")
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "articles.db"))

    settings = Settings.from_env(tmp_path / "missing.env")

    assert settings.timezone_label == "UTC+05:00"
    assert settings.local_timezone.utcoffset(None) == timedelta(hours=5)


def test_settings_reject_invalid_timezone_offset(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "test-chat")
    monkeypatch.setenv("TIMEZONE_OFFSET", "+15:00")

    with pytest.raises(ConfigurationError, match="between -14:00 and \\+14:00"):
        Settings.from_env(tmp_path / "missing.env")
