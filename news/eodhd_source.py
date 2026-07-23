import time
from typing import List

import requests

from api_logger import record_api_call
from config import EODHD_API_KEY
from models import NormalizedNewsItem
from news.base import NewsSource


class EODHDSource(NewsSource):
    name = "eodhd"
    BASE_URL = "https://eodhd.com/api/news"

    def fetch(self, tickers: List[str]) -> List[NormalizedNewsItem]:
        if not EODHD_API_KEY:
            record_api_call(
                service=f"news.{self.name}",
                endpoint=f"GET {self.BASE_URL}",
                status="SKIPPED",
                details="API key not configured",
            )
            return []
        params = {
            "api_token": EODHD_API_KEY,
            "limit": 50,
            "fmt": "json",
        }
        start_time = time.time()
        try:
            resp = requests.get(self.BASE_URL, params=params, timeout=15)
            latency = (time.time() - start_time) * 1000
            resp.raise_for_status()
            data = resp.json() or []
            record_api_call(
                service=f"news.{self.name}",
                endpoint=f"GET {self.BASE_URL}",
                status="SUCCESS",
                status_code=resp.status_code,
                latency_ms=latency,
                details=f"Fetched {len(data)} articles",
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

