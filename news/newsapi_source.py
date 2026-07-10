from typing import List

import requests

from config import NEWSAPI_API_KEY
from models import NormalizedNewsItem
from news.base import NewsSource


class NewsAPISource(NewsSource):
    name = "newsapi"
    BASE_URL = "https://newsapi.org/v2/top-headlines"

    def fetch(self, tickers: List[str]) -> List[NormalizedNewsItem]:
        if not NEWSAPI_API_KEY:
            return []
        params = {
            "apiKey": NEWSAPI_API_KEY,
            "country": "in",
            "category": "business",
            "pageSize": 50,
        }
        try:
            resp = requests.get(self.BASE_URL, params=params, timeout=15)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"[{self.name}] fetch failed: {e}")
            return []

        items = []
        for entry in resp.json().get("articles", []) or []:
            items.append(
                NormalizedNewsItem(
                    source=self.name,
                    headline=entry.get("title", ""),
                    summary=entry.get("description", "") or "",
                    published_at=entry.get("publishedAt", ""),
                    url=entry.get("url", ""),
                )
            )
        return items
