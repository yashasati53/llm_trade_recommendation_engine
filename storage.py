import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from config import DB_PATH
from models import Recommendation


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_at TEXT NOT NULL,
            budget REAL NOT NULL,
            recommendations TEXT NOT NULL,
            api_logs TEXT DEFAULT '[]'
        )
        """
    )
    # Migration check for existing DBs that don't have api_logs column
    cursor = conn.execute("PRAGMA table_info(runs)")
    columns = [row[1] for row in cursor.fetchall()]
    if "api_logs" not in columns:
        conn.execute("ALTER TABLE runs ADD COLUMN api_logs TEXT DEFAULT '[]'")

    conn.commit()
    conn.close()


def save_run(
    budget: float,
    recommendations: List[Recommendation],
    api_logs: Optional[List[Dict[str, Any]]] = None,
) -> int:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute(
        "INSERT INTO runs (run_at, budget, recommendations, api_logs) VALUES (?, ?, ?, ?)",
        (
            datetime.now(timezone.utc).isoformat(),
            budget,
            json.dumps([r.model_dump() for r in recommendations]),
            json.dumps(api_logs or []),
        ),
    )
    conn.commit()
    run_id = cur.lastrowid
    conn.close()
    return run_id


def load_runs(limit: int = 20):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM runs ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    result = []
    for row in rows:
        raw_logs = row["api_logs"] if "api_logs" in row.keys() and row["api_logs"] else "[]"
        try:
            parsed_logs = json.loads(raw_logs)
        except Exception:
            parsed_logs = []
        result.append(
            {
                "id": row["id"],
                "run_at": row["run_at"],
                "budget": row["budget"],
                "recommendations": json.loads(row["recommendations"]),
                "api_logs": parsed_logs,
            }
        )
    return result

