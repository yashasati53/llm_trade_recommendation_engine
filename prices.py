from typing import List

import yfinance as yf

from models import Candidate


def attach_prices(candidates: List[Candidate]) -> List[Candidate]:
    for candidate in candidates:
        yf_ticker = f"{candidate.ticker}.NS"
        try:
            hist = yf.Ticker(yf_ticker).history(period="1d")
            candidate.current_price = (
                float(hist["Close"].iloc[-1]) if not hist.empty else None
            )
        except Exception as e:
            print(f"[prices] failed to fetch price for {candidate.ticker}: {e}")
            candidate.current_price = None
    return [c for c in candidates if c.current_price is not None]
