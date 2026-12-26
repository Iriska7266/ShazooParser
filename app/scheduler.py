import asyncio
import logging
import sqlite3

from telegram.error import TelegramError

from app.config import Settings
from app.database import ArticleStore
from app.feed import FeedError, fetch_articles
from app.formatter import format_digest
from app.telegram_bot import TelegramSender

logger = logging.getLogger(__name__)


class NewsScheduler:
    def __init__(
        self, settings: Settings, store: ArticleStore, sender: TelegramSender
    ) -> None:
        self._settings = settings
        self._store = store
        self._sender = sender

    async def run_once(self) -> None:
        try:
            feed_articles = await fetch_articles(self._settings.feed_url)
        except FeedError:
            logger.exception("Could not read the Shazoo feed; will retry next cycle.")
            return

        try:
            if self._store.initialize_baseline(feed_articles):
                logger.info(
                    "Initial feed baseline stored (%d articles); no old articles sent.",
                    len(feed_articles),
                )
                return
            inserted = self._store.insert_new_articles(feed_articles)
            pending = self._store.get_pending_articles()
        except sqlite3.Error:
            logger.exception("Could not update the local article database.")
            return

        if not pending:
            logger.info("Feed checked; no new articles.")
            return

        logger.info("Found %d new article(s); %d pending for delivery.", inserted, len(pending))
        messages = format_digest(
            pending, self._settings.local_timezone, self._settings.timezone_label
        )
        try:
            await self._sender.send_messages(messages)
        except TelegramError:
            logger.exception(
                "Telegram delivery failed; articles remain pending for retry."
            )
            return

        try:
            self._store.mark_delivered([article.article_id for article in pending])
        except sqlite3.Error:
            logger.exception(
                "Messages were sent, but delivery status could not be saved; "
                "duplicates may be sent on the next cycle."
            )
            return
        logger.info("Delivered %d article(s).", len(pending))

    async def run_forever(self) -> None:
        interval_seconds = self._settings.update_interval_minutes * 60
        while True:
            await self.run_once()
            await asyncio.sleep(interval_seconds)
