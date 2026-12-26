import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from app.models import Article

UTC = timezone.utc


class ArticleStore:
    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS articles (
                    article_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    url TEXT NOT NULL,
                    published_at TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    discovered_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
                    delivered INTEGER NOT NULL DEFAULT 0,
                    delivered_at TEXT
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )

    def initialize_baseline(self, articles: list[Article]) -> bool:
        """Store the current feed as already known once, without sending its backlog."""
        with self._connect() as connection:
            baseline = connection.execute(
                "SELECT value FROM metadata WHERE key = 'baseline_complete'"
            ).fetchone()
            if baseline is not None:
                return False

            connection.executemany(
                """
                INSERT OR IGNORE INTO articles
                    (article_id, title, url, published_at, summary, delivered, delivered_at)
                VALUES (?, ?, ?, ?, ?, 1, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                """,
                [self._article_values(article) for article in articles],
            )
            connection.execute(
                "INSERT INTO metadata (key, value) VALUES ('baseline_complete', '1')"
            )
            return True

    def insert_new_articles(self, articles: list[Article]) -> int:
        with self._connect() as connection:
            cursor = connection.executemany(
                """
                INSERT OR IGNORE INTO articles
                    (article_id, title, url, published_at, summary)
                VALUES (?, ?, ?, ?, ?)
                """,
                [self._article_values(article) for article in articles],
            )
            return max(cursor.rowcount, 0)

    def get_pending_articles(self) -> list[Article]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT article_id, title, url, published_at, summary
                FROM articles
                WHERE delivered = 0
                ORDER BY published_at ASC, article_id ASC
                """
            ).fetchall()
        return [
            Article(
                article_id=row["article_id"],
                title=row["title"],
                url=row["url"],
                published_at=datetime.fromisoformat(row["published_at"]).astimezone(UTC),
                summary=row["summary"],
            )
            for row in rows
        ]

    def mark_delivered(self, article_ids: list[str]) -> None:
        if not article_ids:
            return
        with self._connect() as connection:
            connection.executemany(
                """
                UPDATE articles
                SET delivered = 1,
                    delivered_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE article_id = ?
                """,
                [(article_id,) for article_id in article_ids],
            )

    @staticmethod
    def _article_values(article: Article) -> tuple[str, str, str, str, str]:
        return (
            article.article_id,
            article.title,
            article.url,
            article.published_at.astimezone(UTC).isoformat(),
            article.summary,
        )
