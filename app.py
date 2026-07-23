import pandas as pd
import streamlit as st

from api_logger import LOG_FILE_PATH, get_current_run_log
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

    st.divider()
    st.subheader("📋 API Call Validation Logs")
    st.caption(f"**Log File:** `{LOG_FILE_PATH}`")

st.warning(
    "This tool produces informational output only, not personalized financial advice. "
    "You are responsible for reviewing and executing any trades yourself."
)

budget = st.number_input(
    "Today's total trading budget (₹)", min_value=0.0, value=100000.0, step=1000.0
)

if st.button("Fetch News & Get Recommendations", type="primary"):
    with st.spinner("Fetching news, matching candidates, attaching prices, and running analysis..."):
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

    # Show API logs for the current run immediately
    tracker = get_current_run_log()
    if tracker:
        records = [r.to_dict() for r in tracker.get_records()]
        if records:
            st.divider()
            st.subheader("🔍 Current Run API Call Logs & Validation")
            df_logs = pd.DataFrame(records)
            st.dataframe(
                df_logs[
                    ["timestamp", "service", "status", "status_code", "latency_ms", "endpoint", "details"]
                ],
                use_container_width=True,
            )

st.divider()
st.subheader("Run history")

past_runs = load_runs()
if not past_runs:
    st.caption("No past runs yet.")
else:
    for run in past_runs:
        recs = run.get("recommendations", [])
        logs = run.get("api_logs", [])
        with st.expander(
            f"Run #{run['id']} — {run['run_at']} — budget ₹{run['budget']:,.0f} ({len(recs)} recs, {len(logs)} API calls logged)"
        ):
            st.markdown("#### Recommendations")
            if not recs:
                st.caption("No recommendations generated.")
            for rec in recs:
                st.write(
                    f"- **{rec['ticker']}** {rec['action']} | confidence {rec['confidence']:.0%} | "
                    f"target {rec['target_pct']:+.2f}% | stoploss {rec['stoploss_pct']:+.2f}% | "
                    f"alloc {rec['budget_allocation_pct']:.1f}%"
                )

            if logs:
                st.markdown("#### API Call Logs")
                df_past_logs = pd.DataFrame(logs)
                st.dataframe(
                    df_past_logs[
                        [
                            col
                            for col in [
                                "timestamp",
                                "service",
                                "status",
                                "status_code",
                                "latency_ms",
                                "endpoint",
                                "details",
                            ]
                            if col in df_past_logs.columns
                        ]
                    ],
                    use_container_width=True,
                )

