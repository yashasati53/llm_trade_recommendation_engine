from typing import List

from matcher import load_stock_universe
from models import NormalizedNewsItem
from news.eodhd_source import EODHDSource
from news.gnews_source import GNewsSource
from news.marketaux_source import MarketauxSource
from news.newsapi_source import NewsAPISource
from news.newsdata_source import NewsDataSource

SOURCES = [
    MarketauxSource(),
    EODHDSource(),
    NewsDataSource(),
    GNewsSource(),
    NewsAPISource(),
]


def fetch_all_news() -> List[NormalizedNewsItem]:
    tickers = [s["ticker"] for s in load_stock_universe()]
    all_items: List[NormalizedNewsItem] = []
    for source in SOURCES:
        try:
            all_items.extend(source.fetch(tickers))
        except Exception as e:
            print(f"[{source.name}] unexpected error: {e}")
    return dedupe(all_items)


def dedupe(items: List[NormalizedNewsItem]) -> List[NormalizedNewsItem]:
    seen_urls = set()
    seen_headlines = set()
    deduped = []
    for item in items:
        key_url = item.url.strip().lower()
        key_headline = item.headline.strip().lower()
        if key_url and key_url in seen_urls:
            continue
        if key_headline and key_headline in seen_headlines:
            continue
        if key_url:
            seen_urls.add(key_url)
        if key_headline:
            seen_headlines.add(key_headline)
        deduped.append(item)
    return deduped
