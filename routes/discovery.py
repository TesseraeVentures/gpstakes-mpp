"""
MPP Discovery and admin endpoints — always free (no payment required).

GET /mpp/supported  → full service catalog for agents
GET /mpp/pricing    → compact pricing table
GET /mpp/usage      → usage stats (admin)
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Query

from config import settings
from mpp.pricing import PRICING
from mpp.usage import get_usage_stats

router = APIRouter(prefix="/mpp", tags=["MPP Discovery"])


@router.get("/supported")
async def mpp_supported():
    """
    Service catalog — the first endpoint an AI agent should call.

    Returns all available endpoints, pricing, payment instructions,
    and data coverage statistics.
    """
    endpoints = []
    for path, tier in PRICING.items():
        endpoints.append({
            "path": path,
            "description": tier.description,
            "price": {
                "amount": tier.amount_nano,
                "asset": "TON",
                "display": tier.ton_display,
                "network": settings.TON_NETWORK,
            },
            "example": _EXAMPLES.get(path, path),
        })

    return {
        "service": "GP Stakes — Private Markets Intelligence for AI Agents",
        "version": "1.0.0",
        "protocol": "MPP (Machine Payments Protocol)",
        "x402Version": settings.X402_VERSION,
        "payment": {
            "network": settings.TON_NETWORK,
            "recipient": settings.TON_RECIPIENT,
            "asset": "TON",
            "flow": [
                "1. Call any /api/* endpoint without payment",
                "2. Receive 402 Payment Required with TON payment details",
                "3. Send the specified amount to the recipient address on TON",
                "4. Retry the request with X-Payment-Proof header: {\"txHash\": \"<hash>\", \"network\": \"ton-testnet\"}",
                "5. Receive the data",
            ],
        },
        "endpoints": endpoints,
        "data_coverage": {
            "gp_profiles": 6051,
            "gp_stakes_deals": 128,
            "bdc_positions": 23238,
            "fund_performance_records": 8822,
            "sec_advisers": 6106,
            "oracle_scores": 6069,
            "team_members": 27934,
            "re_transactions": 165539,
        },
    }


@router.get("/pricing")
async def mpp_pricing():
    """Compact pricing table."""
    return {
        "network": settings.TON_NETWORK,
        "recipient": settings.TON_RECIPIENT,
        "asset": "TON",
        "tiers": {
            path: {
                "amount_nano": t.amount_nano,
                "display": t.ton_display,
                "description": t.description,
            }
            for path, t in PRICING.items()
        },
    }


@router.get("/usage")
async def mpp_usage(
    sender: Optional[str] = Query(None, description="Filter by sender address"),
    hours: Optional[int] = Query(None, ge=1, description="Only last N hours"),
):
    """Usage statistics and billing summary."""
    import time

    since = (time.time() - hours * 3600) if hours else None
    return get_usage_stats(sender=sender, since=since)


_EXAMPLES = {
    "/api/search": "/api/search?q=blackstone",
    "/api/fund": "/api/fund/blackstone-capital-partners-ix",
    "/api/oracle": "/api/oracle/blackstone",
    "/api/deals": "/api/deals?gp=apollo",
    "/api/graph": "/api/graph?from=blackstone&relation=co-invested-with",
    "/api/bulk": "/api/bulk?type=fund_performance&limit=100",
}
