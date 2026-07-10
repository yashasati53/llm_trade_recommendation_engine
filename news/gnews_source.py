from typing import List

import requests

from config import GNEWS_API_KEY
from models import NormalizedNewsItem
from news.base import NewsSource


class GNewsSource(NewsSource):
    name = "gnews"
    BASE_URL = "https://gnews.io/api/v4/top-headlines"

    def fetch(self, tickers: List[str]) -> List[NormalizedNewsItem]:
        if not GNEWS_API_KEY:
            return []
        params = {
            "token": GNEWS_API_KEY,
            "country": "in",
            "topic": "business",
            "lang": "en",
            "max": 25,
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
