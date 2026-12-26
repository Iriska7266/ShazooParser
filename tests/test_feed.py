from pathlib import Path

from app.feed import parse_feed


def test_parse_atom_feed_and_clean_html_summary() -> None:
    xml_data = """<?xml version="1.0" encoding="utf-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <title>News &amp; Games</title>
        <link rel="alternate" href="https://example.com/news" />
        <id>https://example.com/news</id>
        <published>2026-12-26T15:00:00+00:00</published>
        <content type="html"><![CDATA[
          <img src="image.jpg" /><div>Text &amp; details...<br />
          <a href="https://example.com/news">Больше</a></div>
        ]]></content>
      </entry>
    </feed>""".encode("utf-8")

    articles = parse_feed(xml_data)

    assert len(articles) == 1
    article = articles[0]
    assert article.article_id == "https://example.com/news"
    assert article.title == "News & Games"
    assert article.url == "https://example.com/news"
    assert article.published_at.isoformat() == "2026-12-26T15:00:00+00:00"
    assert article.summary == "Text & details..."


def test_parse_feed_uses_updated_when_published_is_missing() -> None:
    xml_data = """<feed xmlns="http://www.w3.org/2005/Atom"><entry>
      <title>News</title><link href="https://example.com/news" />
      <id>news-1</id><updated>2026-12-26T15:00:00Z</updated>
      <content type="html">Summary</content>
    </entry></feed>""".encode("utf-8")

    articles = parse_feed(xml_data)

    assert len(articles) == 1
    assert articles[0].published_at.isoformat() == "2026-12-26T15:00:00+00:00"


def test_parse_provided_shazoo_sample() -> None:
    sample_path = Path(__file__).parents[1] / "rss-example.txt"
    sample_data = sample_path.read_bytes()
    xml_start = sample_data.find(b"<feed")
    assert xml_start >= 0

    articles = parse_feed(sample_data[xml_start:])

    assert articles
    assert articles[0].url.startswith("https://shazoo.ru/")
