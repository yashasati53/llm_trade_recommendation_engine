import json
import sqlite3
from datetime import datetime, timezone
from typing import List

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
            recommendations TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def save_run(budget: float, recommendations: List[Recommendation]) -> int:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute(
        "INSERT INTO runs (run_at, budget, recommendations) VALUES (?, ?, ?)",
        (
            datetime.now(timezone.utc).isoformat(),
            budget,
            json.dumps([r.model_dump() for r in recommendations]),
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
        result.append(
            {
                "id": row["id"],
                "run_at": row["run_at"],
                "budget": row["budget"],
                "recommendations": json.loads(row["recommendations"]),
            }
        )
    return result
