from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class NewsItem:
    title: str
    url: str
    source: str
    published_at: datetime
    raw_content: str
    summary: str
    importance_score: int  # 1-10
    category: str  # research/product/industry/policy
    id: Optional[int] = None
    created_at: Optional[datetime] = None
