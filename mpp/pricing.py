"""
Pricing tiers for GP Stakes MPP endpoints.

Amounts are in nanoTON (1 TON = 1_000_000_000 nanoTON).
Tiers are prefix-matched against request paths.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional


@dataclass(frozen=True)
class PriceTier:
    amount_nano: str
    description: str
    ton_display: str


PRICING: Dict[str, PriceTier] = {
    "/api/search": PriceTier(
        amount_nano="10000000",
        description="GP Stakes directory search",
        ton_display="0.01 TON",
    ),
    "/api/fund": PriceTier(
        amount_nano="50000000",
        description="Fund performance & details",
        ton_display="0.05 TON",
    ),
    "/api/oracle": PriceTier(
        amount_nano="100000000",
        description="GP Oracle score & components",
        ton_display="0.1 TON",
    ),
    "/api/deals": PriceTier(
        amount_nano="100000000",
        description="GP stakes deals & BDC positions",
        ton_display="0.1 TON",
    ),
    "/api/graph": PriceTier(
        amount_nano="200000000",
        description="Knowledge graph queries",
        ton_display="0.2 TON",
    ),
    "/api/bulk": PriceTier(
        amount_nano="500000000",
        description="Bulk data export",
        ton_display="0.5 TON",
    ),
}


def get_price_for_path(path: str) -> Optional[PriceTier]:
    """Return the PriceTier for a given request path (longest prefix match)."""
    best_match: Optional[PriceTier] = None
    best_len = 0
    for prefix, tier in PRICING.items():
        if (path == prefix or path.startswith(prefix + "/") or path.startswith(prefix + "?")) and len(prefix) > best_len:
            best_match = tier
            best_len = len(prefix)
    return best_match
