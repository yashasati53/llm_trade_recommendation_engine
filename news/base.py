from abc import ABC, abstractmethod
from typing import List

from models import NormalizedNewsItem


class NewsSource(ABC):
    name: str = "base"

    @abstractmethod
    def fetch(self, tickers: List[str]) -> List[NormalizedNewsItem]:
        """Fetch news. `tickers` is the full stock universe (bare NSE symbols,
        no .NS suffix) -- sources that support entity/symbol-tagged queries
        (e.g. Marketaux) use it to fetch high-precision, pre-tagged news.
        Sources without that capability can ignore it and return items with
        an empty `tickers` field; the matcher falls back to fuzzy text
        matching for those.
        """
        ...
