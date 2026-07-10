import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

MARKETAUX_API_KEY = os.getenv("MARKETAUX_API_KEY", "")
EODHD_API_KEY = os.getenv("EODHD_API_KEY", "")
NEWSDATA_API_KEY = os.getenv("NEWSDATA_API_KEY", "")
GNEWS_API_KEY = os.getenv("GNEWS_API_KEY", "")
NEWSAPI_API_KEY = os.getenv("NEWSAPI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "AAHHJbDWZvGQw70A9wk6_naR3MeiEEB218s")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "8293283568")

STOCKS_CSV_PATH = BASE_DIR / "stocks.csv"
DB_PATH = BASE_DIR / "run_history.db"

# Which LLM backend to use: "claude" or "gemini". Both implement the same
# LLMProvider interface (llm/base.py), so switching is just this one setting.
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "claude").strip().lower()

CLAUDE_MODEL = "claude-sonnet-5"
GEMINI_MODEL = "gemini-2.5-flash"

MAX_RECOMMENDATIONS = 5
MAX_NEWS_PER_CANDIDATE = 5
FUZZY_MATCH_THRESHOLD = 85
