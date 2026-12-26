from datetime import datetime, timezone

from app.database import ArticleStore
from app.models import Article


def _article(article_id: str) -> Article:
    return Article(
        article_id=article_id,
        title=f"Title {article_id}",
        url=f"https://example.com/{article_id}",
        published_at=datetime(2026, 12, 26, 15, tzinfo=timezone.utc),
        summary="Summary",
    )


def test_baseline_skips_existing_articles_and_new_articles_are_pending(tmp_path) -> None:
    store = ArticleStore(tmp_path / "articles.db")
    old_article = _article("old")
    new_article = _article("new")

    assert store.initialize_baseline([old_article]) is True
    assert store.initialize_baseline([old_article]) is False
    assert store.get_pending_articles() == []
    assert store.insert_new_articles([old_article, new_article]) == 1

    pending = store.get_pending_articles()
    assert [article.article_id for article in pending] == ["new"]

    store.mark_delivered(["new"])
    assert store.get_pending_articles() == []
