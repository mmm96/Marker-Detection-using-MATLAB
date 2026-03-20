"""News item model."""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class NewsItem:
    """A single financial news item."""
    headline: str
    source: str
    url: str
    published: Optional[datetime] = None
    layman_summary: str = ""   # plain-English explanation (filled by AnalysisAgent)

    def short_headline(self, max_len: int = 55) -> str:
        if len(self.headline) <= max_len:
            return self.headline
        return self.headline[:max_len - 1] + "…"
