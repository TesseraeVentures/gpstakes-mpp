"""
TON on-chain payment verification via TON Center HTTP API v2.

Strict verification — no fallbacks, no demo mode.
"""
from __future__ import annotations

import base64
import logging
import time
from typing import Optional

import httpx

from config import settings
from mpp.types import PaymentProof, VerificationResult

logger = logging.getLogger("mpp.verify")

_client: Optional[httpx.AsyncClient] = None


def _get_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(timeout=15.0)
    return _client


async def close_client() -> None:
    """Shutdown hook."""
    global _client
    if _client and not _client.is_closed:
        await _client.aclose()
        _client = None


def _b64_to_hex(b64: str) -> str:
    """Convert base64 to hex string."""
    return base64.b64decode(b64).hex()


def _normalize_hash(h: str) -> str:
    """Normalize a tx hash to lowercase hex for comparison."""
    # If it looks like base64 (contains +, /, or = and isn't all hex), decode it
    try:
        if any(c in h for c in "+/=") or not all(c in "0123456789abcdefABCDEF" for c in h):
            return _b64_to_hex(h).lower()
    except Exception:
        pass
    return h.lower().strip()


async def verify_ton_payment(
    proof: PaymentProof,
    required_amount_nano: str,
    recipient: str,
) -> VerificationResult:
    """
    Verify a TON transaction meets payment requirements.

    Steps:
      1. Fetch recent transactions for the recipient address
      2. Find the matching transaction by hash
      3. Verify amount >= required
      4. Verify transaction is recent enough
    """
    client = _get_client()
    target_hash = _normalize_hash(proof.txHash)

    headers = {}
    if settings.TONCENTER_API_KEY:
        headers["X-API-Key"] = settings.TONCENTER_API_KEY

    try:
        # Fetch recent incoming transactions for the recipient
        resp = await client.get(
            f"{settings.TONCENTER_API}/getTransactions",
            params={
                "address": recipient.strip(),
                "limit": settings.TX_SCAN_LIMIT,
            },
            headers=headers,
        )

        if resp.status_code != 200:
            return VerificationResult(
                valid=False,
                reason=f"TON API returned HTTP {resp.status_code}",
            )

        data = resp.json()
        if not data.get("ok"):
            return VerificationResult(
                valid=False,
                reason=f"TON API error: {data.get('error', 'unknown')}",
            )

        transactions = data.get("result", [])
        if not transactions:
            return VerificationResult(
                valid=False,
                reason="No recent transactions found for recipient",
            )

        # Search for matching transaction
        matched_tx = None
        for tx in transactions:
            tx_id = tx.get("transaction_id", {})
            tx_hash_raw = tx_id.get("hash", "")

            # Compare normalized hashes
            try:
                tx_hash_norm = _normalize_hash(tx_hash_raw)
            except Exception:
                continue

            if tx_hash_norm == target_hash:
                matched_tx = tx
                break

        if matched_tx is None:
            return VerificationResult(
                valid=False,
                reason=f"Transaction {proof.txHash} not found in {len(transactions)} recent recipient transactions",
            )

        # Verify the tx is an incoming transfer (has in_msg with value)
        in_msg = matched_tx.get("in_msg")
        if not in_msg:
            return VerificationResult(
                valid=False,
                reason="Transaction has no incoming message",
            )

        value = str(in_msg.get("value", "0"))

        # Verify amount
        if int(value) < int(required_amount_nano):
            return VerificationResult(
                valid=False,
                reason=f"Insufficient payment: received {value} nanoTON, required {required_amount_nano}",
                amount_nano=value,
            )

        # Verify recency
        utime = matched_tx.get("utime", 0)
        age = time.time() - utime
        if age > settings.TX_MAX_AGE_SECONDS:
            return VerificationResult(
                valid=False,
                reason=f"Transaction too old: {int(age)}s (max {settings.TX_MAX_AGE_SECONDS}s)",
                amount_nano=value,
                utime=utime,
            )

        sender = in_msg.get("source", "")
        return VerificationResult(
            valid=True,
            reason="verified",
            amount_nano=value,
            sender=sender,
            utime=utime,
        )

    except httpx.TimeoutException:
        logger.error("Timeout verifying tx %s", proof.txHash)
        return VerificationResult(
            valid=False,
            reason="TON API timeout — try again",
        )
    except Exception as exc:
        logger.exception("Error verifying tx %s", proof.txHash)
        return VerificationResult(
            valid=False,
            reason=f"Verification error: {type(exc).__name__}: {exc}",
        )
