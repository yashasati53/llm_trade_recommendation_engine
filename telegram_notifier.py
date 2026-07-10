import html
import requests
from typing import List

from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
from models import Recommendation


def send_recommendations(budget: float, recommendations: List[Recommendation]) -> None:
    """
    Sends the generated trade recommendations to the configured Telegram chat/channel.
    """
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("[telegram] Bot token or chat ID not configured, skipping notifications.")
        return

    if not recommendations:
        message = "<b>Intraday Trade Recommendation Engine</b>\n\nNo recommendations for today."
    else:
        message = "<b>Intraday Trade Recommendation Engine</b>\n"
        message += f"Today's Budget: ₹{budget:,.0f}\n\n"

        for i, rec in enumerate(recommendations, 1):
            amount = budget * rec.budget_allocation_pct / 100
            action_emoji = "🟢 BUY" if rec.action == "BUY" else "🔴 SELL"
            message += f"{i}. <b>{rec.ticker}</b> — {action_emoji}\n"
            message += f"• Confidence: {rec.confidence:.0%}\n"
            message += f"• Budget Allocation: {rec.budget_allocation_pct:.1f}% (₹{amount:,.0f})\n"
            message += f"• Target: {rec.target_pct:+.2f}%\n"
            message += f"• Stoploss: {rec.stoploss_pct:+.2f}%\n"
            message += f"• Rationale: {html.escape(rec.rationale)}\n\n"

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
    }

    try:
        response = requests.post(url, json=payload, timeout=10)
        if response.status_code != 200:
            try:
                err_desc = response.json().get("description", "Unknown Telegram Error")
            except Exception:
                err_desc = response.text
            raise ValueError(f"Telegram error: {err_desc}")
        print("[telegram] Recommendations sent successfully.")
    except Exception as e:
        print(f"[telegram] Failed to send recommendations: {e}")


def send_test_message() -> bool:
    """
    Sends a test message to Telegram to verify the credentials.
    """
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        raise ValueError("Telegram Bot Token or Chat ID is not configured.")

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": (
            "🤖 <b>Intraday Trade Recommendation Engine</b>\n\n"
            "This is a test message to confirm your Telegram connection is working correctly!"
        ),
        "parse_mode": "HTML",
    }

    response = requests.post(url, json=payload, timeout=10)
    if response.status_code != 200:
        try:
            err_desc = response.json().get("description", "Unknown Telegram Error")
        except Exception:
            err_desc = response.text
        raise ValueError(f"Telegram error: {err_desc}")
    return True
