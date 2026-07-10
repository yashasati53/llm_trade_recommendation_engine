from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class NormalizedNewsItem(BaseModel):
    source: str
    headline: str
    summary: str = ""
    published_at: str = ""
    url: str = ""
    tickers: List[str] = Field(default_factory=list)


class Candidate(BaseModel):
    ticker: str
    company_name: str
    current_price: Optional[float] = None
    news: List[NormalizedNewsItem] = Field(default_factory=list)


class Recommendation(BaseModel):
    ticker: str
    action: Literal["BUY", "SELL"]
    confidence: float = Field(ge=0, le=1)
    target_pct: float
    stoploss_pct: float
    budget_allocation_pct: float = Field(ge=0, le=100)
    rationale: str


class RecommendationsResponse(BaseModel):
    recommendations: List[Recommendation] = Field(default_factory=list, max_length=5)
