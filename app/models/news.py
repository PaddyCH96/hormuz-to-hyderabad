from dataclasses import dataclass


@dataclass
class NewsItem:
    source: str
    title: str
    summary: str
    published: str
    link: str
