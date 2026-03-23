"""
GP Stakes MPP Gateway — Configuration

All settings are overridable via environment variables.
"""
from __future__ import annotations

import os
from pathlib import Path


class Settings:
    """Application settings."""

    # ── TON Payment ──────────────────────────────────────────────────
    TON_RECIPIENT: str = os.getenv(
        "TON_RECIPIENT",
        "EQDrjaLahLkMB-hMCmkzOyBuHJ186Qg0DNQeZozmbt3JFPfg",
    )
    TON_NETWORK: str = os.getenv("TON_NETWORK", "ton-testnet")
    TONCENTER_API: str = os.getenv(
        "TONCENTER_API", "https://testnet.toncenter.com/api/v2"
    )
    TONCENTER_API_KEY: str = os.getenv("TONCENTER_API_KEY", "")  # optional, raises rate limit

    # Payment window: how long a 402 response stays valid
    PAYMENT_VALIDITY_SECONDS: int = int(os.getenv("PAYMENT_VALIDITY_SECONDS", "600"))
    # Max age of a TON transaction we'll accept as proof
    TX_MAX_AGE_SECONDS: int = int(os.getenv("TX_MAX_AGE_SECONDS", "900"))
    # How many recent txs to scan on the recipient wallet
    TX_SCAN_LIMIT: int = int(os.getenv("TX_SCAN_LIMIT", "30"))

    # ── Upstream GP Stakes API ───────────────────────────────────────
    UPSTREAM_URL: str = os.getenv("UPSTREAM_URL", "http://127.0.0.1:8000")
    UPSTREAM_TIMEOUT: float = float(os.getenv("UPSTREAM_TIMEOUT", "15.0"))

    # ── Server ───────────────────────────────────────────────────────
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8800"))

    # ── Rate limiting (per payer address) ────────────────────────────
    RATE_LIMIT_REQUESTS: int = int(os.getenv("RATE_LIMIT_REQUESTS", "60"))
    RATE_LIMIT_WINDOW_SECONDS: int = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))

    # ── Usage tracking ───────────────────────────────────────────────
    DATA_DIR: Path = Path(os.getenv("MPP_DATA_DIR", "/opt/gpstakes-mpp/data"))
    DB_PATH: Path = DATA_DIR / "usage.db"

    # ── Protocol ─────────────────────────────────────────────────────
    X402_VERSION: int = 1

    def __init__(self):
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)


settings = Settings()
