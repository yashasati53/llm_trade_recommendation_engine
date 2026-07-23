import time
from typing import List

import requests

from api_logger import record_api_call
from config import NEWSAPI_API_KEY
from models import NormalizedNewsItem
from news.base import NewsSource


class NewsAPISource(NewsSource):
    name = "newsapi"
    BASE_URL = "https://newsapi.org/v2/top-headlines"

    def fetch(self, tickers: List[str]) -> List[NormalizedNewsItem]:
        if not NEWSAPI_API_KEY:
            record_api_call(
                service=f"news.{self.name}",
                endpoint=f"GET {self.BASE_URL}",
                status="SKIPPED",
                details="API key not configured",
            )
            return []
        params = {
            "apiKey": NEWSAPI_API_KEY,
            "country": "in",
            "category": "business",
            "pageSize": 50,
        }
        start_time = time.time()
        try:
            resp = requests.get(self.BASE_URL, params=params, timeout=15)
            latency = (time.time() - start_time) * 1000
            resp.raise_for_status()
            articles = resp.json().get("articles", []) or []
            record_api_call(
                service=f"news.{self.name}",
                endpoint=f"GET {self.BASE_URL}",
                status="SUCCESS",
                status_code=resp.status_code,
                latency_ms=latency,
                details=f"Fetched {len(articles)} articles",
            )
        except requests.RequestException as e:
            latency = (time.time() - start_time) * 1000
            status_code = getattr(e.response, "status_code", None) if hasattr(e, "response") else None
            record_api_call(
                service=f"news.{self.name}",
                endpoint=f"GET {self.BASE_URL}",
                status="FAILED",
                status_code=status_code,
                latency_ms=latency,
                details=f"Fetch failed: {e}",
            )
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

