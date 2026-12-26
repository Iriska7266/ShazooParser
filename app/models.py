from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class Article:
    article_id: str
    title: str
    url: str
    published_at: datetime
    summary: str
