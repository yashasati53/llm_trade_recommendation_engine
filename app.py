import streamlit as st

from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
from orchestrator import run_pipeline
from storage import load_runs
from telegram_notifier import send_test_message

st.set_page_config(page_title="Intraday Trade Recommendation Engine", layout="wide")
st.title("Intraday Trade Recommendation Engine")

with st.sidebar:
    st.subheader("Telegram Notifications")
    if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID:
        st.success("✅ Configured")
        # Mask chat ID for security but show last/first few chars
        masked_chat_id = (
            f"{TELEGRAM_CHAT_ID[:3]}...{TELEGRAM_CHAT_ID[-3:]}"
            if len(TELEGRAM_CHAT_ID) > 6
            else TELEGRAM_CHAT_ID
        )
        st.caption(f"**Chat ID:** `{masked_chat_id}`")
        if st.button("Send Test Message", type="secondary"):
            with st.spinner("Sending test message..."):
                try:
                    send_test_message()
                    st.toast("Test message sent successfully!", icon="✅")
                except Exception as e:
                    st.error(f"Failed to send: {e}")
    else:
        st.warning("⚠️ Not Configured")
        st.info(
            "To enable Telegram alerts, define `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in your `.env` file."
        )

st.warning(
    "This tool produces informational output only, not personalized financial advice. "
    "You are responsible for reviewing and executing any trades yourself."
)

budget = st.number_input(
    "Today's total trading budget (₹)", min_value=0.0, value=100000.0, step=1000.0
)

if st.button("Fetch News & Get Recommendations", type="primary"):
    with st.spinner("Fetching news, matching candidates, and running analysis..."):
        try:
            recommendations = run_pipeline(budget)
            error = None
        except Exception as e:
            recommendations = []
            error = str(e)

    if error:
        st.error(f"Run failed: {error}")
    elif not recommendations:
        st.info(
            "No recommendations for today — nothing in the fetched news looked like "
            "an attractive intraday trade, or no candidates matched the stock universe."
        )
    else:
        for rec in recommendations:
            amount = budget * rec.budget_allocation_pct / 100
            with st.expander(
                f"{rec.ticker} — {rec.action} (confidence {rec.confidence:.0%}, ₹{amount:,.0f})"
            ):
                st.write(f"**Target:** {rec.target_pct:+.2f}%")
                st.write(f"**Stoploss:** {rec.stoploss_pct:+.2f}%")
                st.write(f"**Budget allocation:** {rec.budget_allocation_pct:.1f}%")
                st.write(f"**Rationale:** {rec.rationale}")

st.divider()
st.subheader("Run history")

past_runs = load_runs()
if not past_runs:
    st.caption("No past runs yet.")
else:
    for run in past_runs:
        with st.expander(
            f"Run #{run['id']} — {run['run_at']} — budget ₹{run['budget']:,.0f}"
        ):
            if not run["recommendations"]:
                st.caption("No recommendations.")
            for rec in run["recommendations"]:
                st.write(
                    f"- **{rec['ticker']}** {rec['action']} | confidence {rec['confidence']:.0%} | "
                    f"target {rec['target_pct']:+.2f}% | stoploss {rec['stoploss_pct']:+.2f}% | "
                    f"alloc {rec['budget_allocation_pct']:.1f}%"
                )
