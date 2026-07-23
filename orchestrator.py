from typing import Dict, List, Tuple

from api_logger import APICallRecord, start_run_log
from config import LLM_PROVIDER
from llm.base import LLMProvider
from matcher import build_candidates
from models import Recommendation
from normalize import fetch_all_news
from prices import attach_prices
from storage import init_db, save_run
from telegram_notifier import send_recommendations
from validator import validate_recommendations

init_db()


def _build_llm_provider() -> LLMProvider:
    if LLM_PROVIDER == "gemini":
        from llm.gemini_provider import GeminiProvider

        return GeminiProvider()
    if LLM_PROVIDER == "claude":
        from llm.claude_provider import ClaudeProvider

        return ClaudeProvider()
    raise ValueError(f"Unknown LLM_PROVIDER: {LLM_PROVIDER!r} (expected 'claude' or 'gemini')")


_llm_provider = _build_llm_provider()


def run_pipeline(budget: float) -> List[Recommendation]:
    log_tracker = start_run_log()
    try:
        news_items = fetch_all_news()
        candidates = build_candidates(news_items)
        candidates = attach_prices(candidates)

        llm_response = _llm_provider.analyze(candidates, budget)
        recommendations = validate_recommendations(llm_response, candidates)

        try:
            send_recommendations(budget, recommendations)
        except Exception as e:
            print(f"[telegram] Failsafe caught error during notification: {e}")

        api_logs = [r.to_dict() for r in log_tracker.get_records()]
        save_run(budget, recommendations, api_logs=api_logs)

        return recommendations
    except Exception as e:
        api_logs = [r.to_dict() for r in log_tracker.get_records()]
        save_run(budget, [], api_logs=api_logs)
        raise e

