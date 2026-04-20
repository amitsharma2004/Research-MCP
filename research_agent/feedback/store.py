"""SQLite-backed feedback store."""
from __future__ import annotations

import aiosqlite
from datetime import datetime
from typing import List, Dict, Any

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    query TEXT NOT NULL,
    rating INTEGER NOT NULL,
    correction TEXT,
    timestamp TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_feedback_query ON feedback(query);
CREATE INDEX IF NOT EXISTS idx_feedback_rating ON feedback(rating);
"""


async def init_db() -> None:
    async with aiosqlite.connect(config.SQLITE_DB_PATH) as db:
        await db.executescript(SCHEMA)
        await db.commit()


async def save_feedback(
    run_id: str, query: str, rating: int, correction: str | None
) -> None:
    try:
        async with aiosqlite.connect(config.SQLITE_DB_PATH) as db:
            try:
                await db.execute(
                    "INSERT INTO feedback (run_id, query, rating, correction, timestamp) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (run_id, query, int(rating), correction or "", datetime.utcnow().isoformat()),
                )
                await db.commit()
            except Exception:
                await db.rollback()
                raise
    except Exception as exc:
        print(f"[feedback.store] save_feedback failed: {exc}")
        raise


async def get_low_rated_runs(
    query: str, threshold: float = 3.0, limit: int = 10
) -> List[Dict[str, Any]]:
    """Naive keyword overlap match (vector similarity is handled in memory layer)."""
    try:
        terms = [t.lower() for t in query.split() if len(t) > 3][:6]
        if not terms:
            return []
        like_clauses = " OR ".join(["LOWER(query) LIKE ?"] * len(terms))
        params = [f"%{t}%" for t in terms]
        sql = (
            f"SELECT run_id, query, rating, correction, timestamp "
            f"FROM feedback WHERE rating < ? AND ({like_clauses}) "
            f"ORDER BY timestamp DESC LIMIT ?"
        )
        async with aiosqlite.connect(config.SQLITE_DB_PATH) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(sql, [threshold, *params, limit])
            rows = await cur.fetchall()
            return [dict(r) for r in rows]
    except Exception as exc:
        print(f"[feedback.store] get_low_rated_runs failed: {exc}")
        return []
