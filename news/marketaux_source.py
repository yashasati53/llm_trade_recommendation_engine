import time
from typing import List

import requests

from api_logger import record_api_call
from config import MARKETAUX_API_KEY
from models import NormalizedNewsItem
from news.base import NewsSource

# Marketaux free-tier usage cap is ~100 requests/day (X-Usagelimit-Limit header).
# Batch size is sized so a full-universe scan (~2000 NSE stocks) costs ~8-9
# requests, leaving headroom for several runs a day. It also stays well under
# the request URL length that triggers a 520 from Marketaux's edge (an
# unbatched ~2000-symbol query is ~23k chars and fails outright).
BATCH_SIZE = 250


class MarketauxSource(NewsSource):
    name = "marketaux"
    BASE_URL = "https://api.marketaux.com/v1/news/all"

    def fetch(self, tickers: List[str]) -> List[NormalizedNewsItem]:
        if not MARKETAUX_API_KEY:
            record_api_call(
                service=f"news.{self.name}",
                endpoint=f"GET {self.BASE_URL}",
                status="SKIPPED",
                details="API key not configured",
            )
            return []
        if not tickers:
            return []

        # Marketaux uses Yahoo-Finance-style suffixes (RELIANCE.NS for NSE).
        # A bare symbol like "INFY" resolves ambiguously -- it silently
        # matched Infosys's NYSE ADR instead of the NSE listing in testing --
        # so every symbol must carry the .NS suffix explicitly.
        known_tickers = set(tickers)
        items: List[NormalizedNewsItem] = []

        for start in range(0, len(tickers), BATCH_SIZE):
            batch = tickers[start : start + BATCH_SIZE]
            symbols = ",".join(f"{t}.NS" for t in batch)
            start_time = time.time()
            req_url = f"{self.BASE_URL}?symbols={symbols[:40]}...&language=en&limit=50"
            try:
                resp = requests.get(
                    self.BASE_URL,
                    params={
                        "symbols": symbols,
                        "filter_entities": "true",
                        "language": "en",
                        "limit": 50,
                        "api_token": MARKETAUX_API_KEY,
                    },
                    timeout=20,
                )
                latency = (time.time() - start_time) * 1000
                resp.raise_for_status()
                data = resp.json().get("data", []) or []
                record_api_call(
                    service=f"news.{self.name}",
                    endpoint=f"GET {self.BASE_URL}",
                    status="SUCCESS",
                    status_code=resp.status_code,
                    latency_ms=latency,
                    details=f"Batch {start//BATCH_SIZE + 1}: fetched {len(data)} articles for {len(batch)} symbols",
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
                    details=f"Batch {start//BATCH_SIZE + 1} failed: {e}",
                )
                print(f"[{self.name}] batch fetch failed: {e}")
                continue

            remaining = resp.headers.get("X-Usagelimit-Remaining")
            if remaining is not None:
                print(f"[{self.name}] daily requests remaining: {remaining}")

            for entry in resp.json().get("data", []) or []:
                matched_tickers = sorted(
                    {
                        ent["symbol"].split(".")[0]
                        for ent in entry.get("entities", []) or []
                        if ent.get("symbol", "").split(".")[0] in known_tickers
                    }
                )
                items.append(
                    NormalizedNewsItem(
                        source=self.name,
                        headline=entry.get("title", ""),
                        summary=entry.get("description", "") or entry.get("snippet", ""),
                        published_at=entry.get("published_at", ""),
                        url=entry.get("url", ""),
                        tickers=matched_tickers,
                    )
                )
        return items

