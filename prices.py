import time
from typing import List

import yfinance as yf

from api_logger import record_api_call
from models import Candidate


def attach_prices(candidates: List[Candidate]) -> List[Candidate]:
    if not candidates:
        return []

    ticker_map = {f"{c.ticker}.NS": c for c in candidates}
    yf_tickers = list(ticker_map.keys())

    start_time = time.time()
    try:
        # Use batch download with progress=False to fetch all candidate prices in 1 HTTP call
        data = yf.download(
            tickers=yf_tickers,
            period="1d",
            progress=False,
            timeout=10,
            ignore_tz=True,
        )
        latency = (time.time() - start_time) * 1000

        fetched_count = 0
        for yf_ticker, candidate in ticker_map.items():
            price = None
            try:
                if len(yf_tickers) == 1:
                    if "Close" in data and not data["Close"].dropna().empty:
                        price = float(data["Close"].dropna().iloc[-1])
                else:
                    if "Close" in data and yf_ticker in data["Close"]:
                        series = data["Close"][yf_ticker].dropna()
                        if not series.empty:
                            price = float(series.iloc[-1])
            except Exception:
                price = None

            if price is not None:
                candidate.current_price = price
                fetched_count += 1
            else:
                candidate.current_price = None

        record_api_call(
            service="prices.yfinance",
            endpoint=f"yf.download({len(yf_tickers)} tickers, period=1d)",
            status="SUCCESS" if fetched_count > 0 else "FAILED",
            status_code=200 if fetched_count > 0 else 404,
            latency_ms=latency,
            details=f"Batch fetched prices for {fetched_count}/{len(candidates)} candidate tickers",
        )
    except Exception as e:
        latency = (time.time() - start_time) * 1000
        record_api_call(
            service="prices.yfinance",
            endpoint=f"yf.download({len(yf_tickers)} tickers, period=1d)",
            status="FAILED",
            status_code=500,
            latency_ms=latency,
            details=f"Batch price fetch error: {e}",
        )
        print(f"[prices] batch price fetch error: {e}")
        # Fallback to individual fetch if batch fails
        for candidate in candidates:
            _fetch_single_price(candidate)

    return [c for c in candidates if c.current_price is not None]


def _fetch_single_price(candidate: Candidate):
    yf_ticker = f"{candidate.ticker}.NS"
    start_time = time.time()
    try:
        hist = yf.Ticker(yf_ticker).history(period="1d", timeout=5)
        latency = (time.time() - start_time) * 1000
        if not hist.empty and "Close" in hist:
            candidate.current_price = float(hist["Close"].iloc[-1])
            record_api_call(
                service="prices.yfinance",
                endpoint=f"yfinance.Ticker({yf_ticker}).history(1d)",
                status="SUCCESS",
                status_code=200,
                latency_ms=latency,
                details=f"Ticker: {candidate.ticker}, Price: ₹{candidate.current_price:,.2f}",
            )
        else:
            candidate.current_price = None
            record_api_call(
                service="prices.yfinance",
                endpoint=f"yfinance.Ticker({yf_ticker}).history(1d)",
                status="FAILED",
                status_code=404,
                latency_ms=latency,
                details=f"Ticker: {candidate.ticker}, empty history returned",
            )
    except Exception as e:
        latency = (time.time() - start_time) * 1000
        record_api_call(
            service="prices.yfinance",
            endpoint=f"yfinance.Ticker({yf_ticker}).history(1d)",
            status="FAILED",
            status_code=500,
            latency_ms=latency,
            details=f"Ticker: {candidate.ticker}, error: {e}",
        )
        candidate.current_price = None


