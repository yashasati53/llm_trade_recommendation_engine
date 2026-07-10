import csv
import re
from typing import Dict, List

from rapidfuzz import fuzz

from config import FUZZY_MATCH_THRESHOLD, MAX_NEWS_PER_CANDIDATE, STOCKS_CSV_PATH
from models import Candidate, NormalizedNewsItem

_LEGAL_SUFFIX_RE = re.compile(
    r"\s+(private\s+)?(limited|ltd\.?)\s*$", flags=re.IGNORECASE
)
_WORD_RE = re.compile(r"[a-z0-9]+")


def _strip_legal_suffix(name: str) -> str:
    return _LEGAL_SUFFIX_RE.sub("", name).strip()


def _tokenize(text: str) -> List[str]:
    return _WORD_RE.findall(text.lower())


def load_stock_universe() -> List[Dict[str, str]]:
    stocks = []
    with open(STOCKS_CSV_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            stocks.append(
                {
                    "ticker": row["ticker"].strip(),
                    "company_name": row["company_name"].strip(),
                }
            )
    return stocks


def build_candidates(news_items: List[NormalizedNewsItem]) -> List[Candidate]:
    stocks = load_stock_universe()

    # match_name: legal-suffix stripped, used only for scoring (display keeps
    # the original company_name). first_token is the company's most
    # distinctive word (usually the brand name) — requiring it to literally
    # appear in the news text guards against short company names like
    # "NK Industries" / "PI Industries" scoring high on shared generic words
    # ("Industries") alone via token_set_ratio, even when "NK"/"PI" never
    # appears anywhere in the text.
    for stock in stocks:
        match_name = _strip_legal_suffix(stock["company_name"])
        stock["match_name"] = match_name
        tokens = _tokenize(match_name)
        stock["first_token"] = tokens[0] if tokens else None

    stock_by_ticker = {s["ticker"]: s for s in stocks}
    candidate_news: Dict[str, List[NormalizedNewsItem]] = {}

    # Fast path: news already entity-tagged with confirmed tickers (e.g. from
    # Marketaux's symbol-based query) skips fuzzy matching entirely.
    tagged_items = [item for item in news_items if item.tickers]
    untagged_items = [item for item in news_items if not item.tickers]

    for item in tagged_items:
        for ticker in item.tickers:
            if ticker in stock_by_ticker:
                candidate_news.setdefault(ticker, []).append(item)

    # Fallback: fuzzy-match items with no confirmed tickers (sources without
    # entity tagging) against the full stock universe.
    for item in untagged_items:
        text = f"{item.headline} {item.summary}"
        if not text.strip():
            continue
        text_tokens = set(_tokenize(text))

        for stock in stocks:
            if stock["first_token"] is None or stock["first_token"] not in text_tokens:
                continue
            score = fuzz.token_set_ratio(text, stock["match_name"])
            if score >= FUZZY_MATCH_THRESHOLD:
                candidate_news.setdefault(stock["ticker"], []).append(item)

    candidates = []
    for stock in stocks:
        ticker = stock["ticker"]
        if ticker in candidate_news:
            candidates.append(
                Candidate(
                    ticker=ticker,
                    company_name=stock["company_name"],
                    news=candidate_news[ticker][:MAX_NEWS_PER_CANDIDATE],
                )
            )
    return candidates
