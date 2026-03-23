"""
FastAPI middleware — enforces TON payment for all priced /api/* endpoints.

Flow:
  1. Match path to price tier
  2. No X-Payment-Proof → 402 with payment instructions
  3. Proof present → verify on-chain → check replay → check rate limit → proceed
  4. Log usage
"""
from __future__ import annotations

import json
import logging
import time

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Callable
RequestResponseCallType = Callable

from config import settings
from mpp.pricing import get_price_for_path
from mpp.types import ErrorCode, PaymentAccept, PaymentProof, PaymentRequired
from mpp.usage import check_rate_limit, is_tx_used, log_usage, mark_tx_used
from mpp.verify import verify_ton_payment

logger = logging.getLogger("mpp.middleware")

# Paths exempt from payment
FREE_PATHS = frozenset({
    "/",
    "/health",
    "/docs",
    "/openapi.json",
    "/redoc",
    "/favicon.ico",
})

FREE_PREFIXES = ("/mpp/",)


def _make_402(tier, request_url: str) -> JSONResponse:
    """Build a 402 Payment Required response."""
    accept = PaymentAccept(
        network=settings.TON_NETWORK,
        recipient=settings.TON_RECIPIENT,
        amount=tier.amount_nano,
        asset="TON",
        description=tier.description,
    )
    body = PaymentRequired(
        x402Version=settings.X402_VERSION,
        accepts=[accept],
        endpoint=request_url,
        validFor=settings.PAYMENT_VALIDITY_SECONDS,
        error=ErrorCode.PAYMENT_REQUIRED,
    )
    return JSONResponse(
        status_code=402,
        content=body.model_dump(),
        headers={
            "X-402-Version": str(settings.X402_VERSION),
            "X-Payment-Network": settings.TON_NETWORK,
            "X-Payment-Recipient": settings.TON_RECIPIENT,
            "X-Payment-Amount": tier.amount_nano,
        },
    )


def _error(status: int, code: ErrorCode, detail: str, **extra) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"error": code.value, "detail": detail, **extra},
    )


class MPPPaymentMiddleware(BaseHTTPMiddleware):
    """Enforce TON payment for priced endpoints."""

    async def dispatch(self, request: Request, call_next: RequestResponseCallType) -> Response:
        path = request.url.path

        # Skip free paths
        if path in FREE_PATHS or any(path.startswith(p) for p in FREE_PREFIXES):
            return await call_next(request)

        # Check pricing
        tier = get_price_for_path(path)
        if tier is None:
            return await call_next(request)

        # ── Require payment proof ────────────────────────────────────
        proof_header = request.headers.get("X-Payment-Proof") or request.headers.get("x-payment-proof")

        if not proof_header:
            return _make_402(tier, str(request.url))

        # ── Parse proof ──────────────────────────────────────────────
        try:
            proof_data = json.loads(proof_header)
            proof = PaymentProof(**proof_data)
        except (json.JSONDecodeError, Exception) as exc:
            return _error(400, ErrorCode.INVALID_PROOF, f"Could not parse X-Payment-Proof: {exc}")

        # ── Replay protection ────────────────────────────────────────
        if is_tx_used(proof.txHash):
            return _error(
                409,
                ErrorCode.TX_ALREADY_USED,
                f"Transaction {proof.txHash} has already been used for a previous request",
            )

        # ── Verify on-chain ──────────────────────────────────────────
        start = time.monotonic()
        result = await verify_ton_payment(
            proof=proof,
            required_amount_nano=tier.amount_nano,
            recipient=settings.TON_RECIPIENT,
        )
        verify_ms = (time.monotonic() - start) * 1000

        if not result.valid:
            return _error(402, ErrorCode.VERIFICATION_FAILED, result.reason)

        # ── Rate limit (by sender address) ───────────────────────────
        sender = result.sender or "unknown"
        if not check_rate_limit(sender):
            return _error(
                429,
                ErrorCode.RATE_LIMITED,
                f"Rate limit exceeded for {sender}: max {settings.RATE_LIMIT_REQUESTS} requests per {settings.RATE_LIMIT_WINDOW_SECONDS}s",
            )

        # ── Mark tx as used ──────────────────────────────────────────
        mark_tx_used(proof.txHash)

        # ── Attach payment context for downstream handlers ───────────
        request.state.payment_verified = True
        request.state.payment_tx = proof.txHash
        request.state.payment_sender = sender
        request.state.payment_amount_nano = result.amount_nano

        logger.info(
            "Payment OK: tx=%s sender=%s amount=%s path=%s verify=%.0fms",
            proof.txHash[:16] + "...",
            sender,
            result.amount_nano,
            path,
            verify_ms,
        )

        # ── Call downstream ──────────────────────────────────────────
        proxy_start = time.monotonic()
        response = await call_next(request)
        total_ms = (time.monotonic() - proxy_start) * 1000

        # ── Log usage ────────────────────────────────────────────────
        log_usage(
            sender=sender,
            tx_hash=proof.txHash,
            endpoint=path,
            amount_nano=tier.amount_nano,
            network=proof.network,
            status_code=response.status_code,
            latency_ms=total_ms,
        )

        # Receipt headers
        response.headers["X-Payment-Status"] = "verified"
        response.headers["X-Payment-Tx"] = proof.txHash

        return response
