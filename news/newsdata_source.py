from typing import List

import requests

from config import NEWSDATA_API_KEY
from models import NormalizedNewsItem
from news.base import NewsSource


class NewsDataSource(NewsSource):
    name = "newsdata"
    BASE_URL = "https://newsdata.io/api/1/news"

    def fetch(self, tickers: List[str]) -> List[NormalizedNewsItem]:
        if not NEWSDATA_API_KEY:
            return []
        params = {
            "apikey": NEWSDATA_API_KEY,
            "country": "in",
            "category": "business",
            "language": "en",
        }
        try:
            resp = requests.get(self.BASE_URL, params=params, timeout=15)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"[{self.name}] fetch failed: {e}")
            return []

        items = []
        for entry in resp.json().get("results", []) or []:
            items.append(
                NormalizedNewsItem(
                    source=self.name,
                    headline=entry.get("title", ""),
                    summary=entry.get("description", "") or "",
                    published_at=entry.get("pubDate", ""),
                    url=entry.get("link", ""),
                )
            )
        return items
