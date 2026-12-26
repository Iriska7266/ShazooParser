import asyncio
import logging
import sys

from app.config import ConfigurationError, Settings
from app.database import ArticleStore
from app.scheduler import NewsScheduler
from app.telegram_bot import TelegramSender


def _configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


async def _run(settings: Settings) -> None:
    store = ArticleStore(settings.database_path)
    sender = TelegramSender(
        token=settings.telegram_bot_token,
        chat_id=settings.telegram_chat_id,
    )
    await sender.start()
    try:
        scheduler = NewsScheduler(settings, store, sender)
        await scheduler.run_forever()
    finally:
        await sender.stop()


def main() -> int:
    _configure_logging()
    try:
        settings = Settings.from_env()
    except ConfigurationError as exc:
        logging.getLogger(__name__).error("Configuration error: %s", exc)
        return 2

    try:
        asyncio.run(_run(settings))
    except KeyboardInterrupt:
        logging.getLogger(__name__).info("Shazoo news digest stopped.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
