from typing import List

import requests

from config import EODHD_API_KEY
from models import NormalizedNewsItem
from news.base import NewsSource


class EODHDSource(NewsSource):
    name = "eodhd"
    BASE_URL = "https://eodhd.com/api/news"

    def fetch(self, tickers: List[str]) -> List[NormalizedNewsItem]:
        if not EODHD_API_KEY:
            return []
        params = {
            "api_token": EODHD_API_KEY,
            "limit": 50,
            "fmt": "json",
        }
        try:
            resp = requests.get(self.BASE_URL, params=params, timeout=15)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"[{self.name}] fetch failed: {e}")
            return []

        items = []
        for entry in resp.json() or []:
            items.append(
                NormalizedNewsItem(
                    source=self.name,
                    headline=entry.get("title", ""),
                    summary=(entry.get("content", "") or "")[:500],
                    published_at=entry.get("date", ""),
                    url=entry.get("link", ""),
                )
            )
        return items
