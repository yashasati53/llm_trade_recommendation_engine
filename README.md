# Intraday Trade Recommendation Engine

Fetches news from multiple APIs, matches it against a stock universe, and asks Claude Sonnet 5
to recommend up to 5 intraday trades with confidence, target, stoploss, and budget allocation.

## Setup

1. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and fill in the keys you have. You don't need all five news
   APIs — sources with no key configured are skipped automatically:
   ```
   ANTHROPIC_API_KEY=       # required — get one at console.anthropic.com
   MARKETAUX_API_KEY=
   EODHD_API_KEY=
   NEWSDATA_API_KEY=
   GNEWS_API_KEY=
   NEWSAPI_API_KEY=
   ```

3. `stocks.csv` needs two columns:
   ```
   ticker,company_name
   RELIANCE,Reliance Industries
   ...
   ```
   `ticker` should be the bare NSE symbol (no `.NS` suffix — that's added automatically when
   fetching prices and querying news). It's currently populated from NSE's official `EQUITY_L.csv`
   master list, filtered to `SERIES == EQ` (2,047 stocks) via `scripts/build_stocks_csv.py` — BE/BZ
   series (trade-for-trade, no intraday MIS orders on most brokers) are excluded on purpose. Re-run
   that script whenever you download a fresh `EQUITY_L.csv` from NSE.

4. Run the app:
   ```
   streamlit run app.py
   ```

## How it works

1. **News fetch** (`news/*.py`) — pulls from up to 5 configured APIs, skipping any without a key.
   Marketaux gets the full ticker universe and queries it directly by symbol
   (`RELIANCE.NS`, batched ~250 at a time to stay under URL-length and daily-quota limits — a
   full-universe scan costs ~9 requests against Marketaux's ~100/day free-tier cap) with
   `filter_entities=true`, so those articles arrive pre-tagged with confirmed tickers.
2. **Normalize + dedupe** (`normalize.py`) — unifies each API's shape and drops duplicate
   headlines/URLs across sources.
3. **Candidate matching** (`matcher.py`) — news already entity-tagged with confirmed tickers
   (Marketaux) attaches directly, no fuzzy matching needed. Everything else (GNews, NewsData,
   NewsAPI, EODHD — none of which do entity tagging) falls back to fuzzy-matching news text
   against `stocks.csv`, guarded so a company's most distinctive word must literally appear in
   the text (stops short names like "NK Industries" from matching on the word "Industries" alone).
   Either way, the LLM only ever sees — and can only recommend — real stocks from your universe.
4. **Price fetch** (`prices.py`) — pulls the latest price for each candidate via `yfinance`
   (NSE tickers, `.NS` suffix), so target/stoploss percentages can be interpreted correctly.
5. **LLM analysis** (`llm/claude_provider.py`) — sends candidates + their news to Claude Sonnet 5
   with a structured JSON schema (`RecommendationsResponse`), so output is always valid.
6. **Validation** (`validator.py`) — drops any ticker not in the candidate list, fixes
   target/stoploss sign consistency, clamps budget allocations to sum ≤ 100%.
7. **Storage** (`storage.py`) — every run is saved to `run_history.db` (SQLite) for later review.

## Notes

- This tool is informational only — it does not place trades. You execute (or don't) manually.
- The 5th news slot (`newsapi_source.py`) uses NewsAPI.org. Swap in another source if you'd
  rather use something else — they all implement the same `NewsSource` interface in `news/base.py`.
- Target/stoploss are expressed as percentage moves from the current price, not absolute prices,
  since the LLM doesn't have live price data — the app computes absolute levels itself if needed.
- Marketaux resolves bare symbols ambiguously (`INFY` alone matched Infosys's NYSE ADR in testing,
  not the NSE listing) — always query with the `.NS` suffix, which `news/marketaux_source.py`
  does automatically.
