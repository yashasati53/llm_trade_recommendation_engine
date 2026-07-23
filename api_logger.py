import logging
import re
import threading
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from config import BASE_DIR

# Ensure logs directory exists
LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(exist_ok=True)
LOG_FILE_PATH = LOGS_DIR / "api_calls.log"

# Configure standard Python logger
logger = logging.getLogger("api_logger")
logger.setLevel(logging.INFO)

# File handler
if not logger.handlers:
    file_handler = logging.FileHandler(LOG_FILE_PATH, encoding="utf-8")
    file_formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(file_formatter)
    logger.addHandler(console_handler)

# Patterns for sensitive key redaction
_SECRET_PATTERNS = [
    (re.compile(r"(bot[0-9]+:)[A-Za-z0-9_-]+"), r"\1[REDACTED]"),
    (re.compile(r"(api_token=)[^&]+", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"(apikey=)[^&]+", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"(token=)[^&]+", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"(key=)[^&]+", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"(authorization:\s*bearer\s+)[^\s]+", re.IGNORECASE), r"\1[REDACTED]"),
]


def sanitize_str(text: str) -> str:
    """Mask secret API keys/tokens from URLs or raw strings."""
    if not text:
        return text
    sanitized = text
    for pattern, replacement in _SECRET_PATTERNS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized


@dataclass
class APICallRecord:
    service: str  # e.g., "news.marketaux", "prices.yfinance", "llm.gemini", "telegram"
    endpoint: str  # e.g., "GET https://api.marketaux.com/v1/news/all", "gemini-2.5-flash"
    status: str  # "SUCCESS", "FAILED", "SKIPPED"
    status_code: Optional[int] = None
    latency_ms: float = 0.0
    details: str = ""
    timestamp: str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).isoformat()
        self.endpoint = sanitize_str(self.endpoint)
        self.details = sanitize_str(self.details)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class RunLogTracker:
    """Tracks API call records for a single pipeline run."""

    def __init__(self):
        self._records: List[APICallRecord] = []

    def record(self, call: APICallRecord):
        self._records.append(call)
        log_msg = (
            f"[{call.service}] [{call.status}] endpoint={call.endpoint} "
            f"code={call.status_code} latency={call.latency_ms:.1f}ms details={call.details}"
        )
        if call.status == "FAILED":
            logger.error(log_msg)
        else:
            logger.info(log_msg)

    def get_records(self) -> List[APICallRecord]:
        return list(self._records)

    def clear(self):
        self._records.clear()


# Thread-local storage for current run logger session
_thread_local = threading.local()


def start_run_log() -> RunLogTracker:
    tracker = RunLogTracker()
    _thread_local.tracker = tracker
    logger.info("=== Started pipeline run API call tracking ===")
    return tracker


def get_current_run_log() -> Optional[RunLogTracker]:
    return getattr(_thread_local, "tracker", None)


def record_api_call(
    service: str,
    endpoint: str,
    status: str,
    status_code: Optional[int] = None,
    latency_ms: float = 0.0,
    details: str = "",
) -> APICallRecord:
    rec = APICallRecord(
        service=service,
        endpoint=endpoint,
        status=status,
        status_code=status_code,
        latency_ms=latency_ms,
        details=details,
    )
    tracker = get_current_run_log()
    if tracker is not None:
        tracker.record(rec)
    else:
        log_msg = (
            f"[{rec.service}] [{rec.status}] endpoint={rec.endpoint} "
            f"code={rec.status_code} latency={rec.latency_ms:.1f}ms details={rec.details}"
        )
        if rec.status == "FAILED":
            logger.error(log_msg)
        else:
            logger.info(log_msg)
    return rec

