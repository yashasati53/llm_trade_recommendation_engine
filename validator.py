from typing import List

from config import MAX_RECOMMENDATIONS
from models import Candidate, Recommendation, RecommendationsResponse


def validate_recommendations(
    response: RecommendationsResponse, candidates: List[Candidate]
) -> List[Recommendation]:
    valid_tickers = {c.ticker for c in candidates}
    recs = [r for r in response.recommendations if r.ticker in valid_tickers]

    recs.sort(key=lambda r: r.confidence, reverse=True)
    recs = recs[:MAX_RECOMMENDATIONS]

    for r in recs:
        if r.action == "BUY":
            r.target_pct = abs(r.target_pct)
            r.stoploss_pct = -abs(r.stoploss_pct)
        else:
            r.target_pct = -abs(r.target_pct)
            r.stoploss_pct = abs(r.stoploss_pct)

    total_alloc = sum(r.budget_allocation_pct for r in recs)
    if total_alloc > 100 and total_alloc > 0:
        scale = 100 / total_alloc
        for r in recs:
            r.budget_allocation_pct = round(r.budget_allocation_pct * scale, 2)

    return recs
