import sys
import time
from pathlib import Path

# Add project root to PYTHONPATH
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from api_logger import start_run_log
from matcher import load_stock_universe
from news.eodhd_source import EODHDSource
from news.gnews_source import GNewsSource
from news.marketaux_source import MarketauxSource
from news.newsapi_source import NewsAPISource
from news.newsdata_source import NewsDataSource


def main():
    sources = [
        MarketauxSource(),
        EODHDSource(),
        NewsDataSource(),
        GNewsSource(),
        NewsAPISource(),
    ]

    tickers = [s["ticker"] for s in load_stock_universe()]
    tracker = start_run_log()

    print("=" * 70)
    print(" TESTING ALL 5 NEWS SOURCE IMPLEMENTATIONS")
    print("=" * 70)

    for src in sources:
        t0 = time.time()
        try:
            items = src.fetch(tickers)
            dt = (time.time() - t0) * 1000
            sample = items[0].headline if items else "No articles found"
            print(f"[{src.name:10s}] -> {len(items):3d} items | Time: {dt:7.1f}ms | Sample: {sample[:50]}")
        except Exception as e:
            dt = (time.time() - t0) * 1000
            print(f"[{src.name:10s}] -> FAILED ({e}) | Time: {dt:7.1f}ms")

    print("\n" + "=" * 70)
    print(" API LOG RECORDS GENERATED")
    print("=" * 70)
    for rec in tracker.get_records():
        code = str(rec.status_code) if rec.status_code else "N/A"
        print(f"  • {rec.service:15s} | Status: {rec.status:7s} | Code: {code:4s} | Latency: {rec.latency_ms:7.1f}ms | {rec.details}")

if __name__ == "__main__":
    main()
