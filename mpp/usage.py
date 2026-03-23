"""
Usage tracking and billing — SQLite-backed.

Tracks:
  - Every paid API call (sender, tx, endpoint, amount, timestamp)
  - Transaction replay protection (each txHash used at most once)
  - Per-payer rate limiting
"""
from __future__ import annotations

import logging
import sqlite3
import threading
import time
from contextlib import contextmanager
from typing import Optional

from config import settings

logger = logging.getLogger("mpp.usage")

_local = threading.local()


def _get_conn() -> sqlite3.Connection:
    """Thread-local SQLite connection."""
    if not hasattr(_local, "conn") or _local.conn is None:
        _local.conn = sqlite3.connect(str(settings.DB_PATH), timeout=10)
        _local.conn.execute("PRAGMA journal_mode=WAL")
        _local.conn.execute("PRAGMA busy_timeout=5000")
        _local.conn.row_factory = sqlite3.Row
    return _local.conn


def init_db() -> None:
    """Create tables if they don't exist."""
    conn = _get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS usage_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            ts          REAL NOT NULL,
            sender      TEXT,
            tx_hash     TEXT NOT NULL,
            endpoint    TEXT NOT NULL,
            amount_nano TEXT NOT NULL,
            network     TEXT NOT NULL DEFAULT 'ton-testnet',
            status_code INTEGER,
            latency_ms  REAL
        );

        CREATE TABLE IF NOT EXISTS used_transactions (
            tx_hash TEXT PRIMARY KEY,
            used_at REAL NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_usage_sender ON usage_log(sender);
        CREATE INDEX IF NOT EXISTS idx_usage_ts ON usage_log(ts);
        CREATE INDEX IF NOT EXISTS idx_usage_endpoint ON usage_log(endpoint);
    """)
    conn.commit()
    logger.info("Usage database initialized at %s", settings.DB_PATH)


def is_tx_used(tx_hash: str) -> bool:
    """Check if a transaction hash has already been used (replay protection)."""
    conn = _get_conn()
    row = conn.execute(
        "SELECT 1 FROM used_transactions WHERE tx_hash = ?", (tx_hash,)
    ).fetchone()
    return row is not None


def mark_tx_used(tx_hash: str) -> None:
    """Mark a transaction hash as consumed."""
    conn = _get_conn()
    conn.execute(
        "INSERT OR IGNORE INTO used_transactions (tx_hash, used_at) VALUES (?, ?)",
        (tx_hash, time.time()),
    )
    conn.commit()


def log_usage(
    *,
    sender: Optional[str],
    tx_hash: str,
    endpoint: str,
    amount_nano: str,
    network: str = "ton-testnet",
    status_code: Optional[int] = None,
    latency_ms: Optional[float] = None,
) -> None:
    """Record a paid API call."""
    conn = _get_conn()
    conn.execute(
        """INSERT INTO usage_log
           (ts, sender, tx_hash, endpoint, amount_nano, network, status_code, latency_ms)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (time.time(), sender, tx_hash, endpoint, amount_nano, network, status_code, latency_ms),
    )
    conn.commit()


def get_usage_stats(sender: Optional[str] = None, since: Optional[float] = None) -> dict:
    """Aggregate usage stats, optionally filtered by sender or time."""
    conn = _get_conn()
    conditions = []
    params = []
    if sender:
        conditions.append("sender = ?")
        params.append(sender)
    if since:
        conditions.append("ts >= ?")
        params.append(since)
    where = "WHERE " + " AND ".join(conditions) if conditions else ""

    row = conn.execute(
        f"SELECT COUNT(*) as calls, COALESCE(SUM(CAST(amount_nano AS INTEGER)), 0) as total_nano FROM usage_log {where}",
        params,
    ).fetchone()

    by_endpoint = conn.execute(
        f"SELECT endpoint, COUNT(*) as calls, SUM(CAST(amount_nano AS INTEGER)) as total_nano FROM usage_log {where} GROUP BY endpoint ORDER BY total_nano DESC",
        params,
    ).fetchall()

    return {
        "total_calls": row["calls"],
        "total_nano": row["total_nano"],
        "total_ton": round(row["total_nano"] / 1_000_000_000, 4),
        "by_endpoint": [
            {"endpoint": r["endpoint"], "calls": r["calls"], "total_nano": r["total_nano"]}
            for r in by_endpoint
        ],
    }


# ── Rate limiting (in-memory, per sender address) ───────────────────────────

_rate_buckets: dict[str, list[float]] = {}
_rate_lock = threading.Lock()


def check_rate_limit(sender: str) -> bool:
    """
    Return True if the sender is within rate limits, False if exceeded.
    Uses a sliding window counter.
    """
    now = time.time()
    window = settings.RATE_LIMIT_WINDOW_SECONDS
    limit = settings.RATE_LIMIT_REQUESTS

    with _rate_lock:
        if sender not in _rate_buckets:
            _rate_buckets[sender] = []

        # Prune expired entries
        bucket = _rate_buckets[sender]
        cutoff = now - window
        _rate_buckets[sender] = [t for t in bucket if t > cutoff]
        bucket = _rate_buckets[sender]

        if len(bucket) >= limit:
            return False

        bucket.append(now)
        return True
