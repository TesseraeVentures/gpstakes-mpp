"""
Fund performance endpoint — proxies to upstream /api/v1/funds/*.

GET /api/fund/{fund_id}
GET /api/fund/{fund_id}/performance
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Path, Query
from typing import Optional

from mpp.proxy import UpstreamError, proxy_get
from routes._mock import MOCK_FUNDS

router = APIRouter(prefix="/api", tags=["Fund Data"])


@router.get("/fund/{fund_id}")
async def get_fund(fund_id: str = Path(..., description="Fund slug or ID")):
    """
    Detailed fund data: performance metrics, team size, sector focus.
    8,822 fund performance records across buyout, credit, RE, infrastructure.
    """
    # Try upstream — the real API uses /api/v1/funds/performance with query params
    try:
        data = await proxy_get(
            "/api/v1/funds/performance",
            params={"query": fund_id.replace("-", " "), "limit": 1},
        )
        if data and isinstance(data, dict) and data.get("results"):
            return {"fund": data["results"][0], "source": "upstream"}
        if data and isinstance(data, list) and len(data) > 0:
            return {"fund": data[0], "source": "upstream"}
    except UpstreamError as exc:
        if exc.status_code >= 500:
            raise HTTPException(status_code=502, detail="Upstream service error")

    # Mock fallback
    fund_key = fund_id.lower().strip()
    if fund_key in MOCK_FUNDS:
        return {**MOCK_FUNDS[fund_key], "source": "mock"}

    # Fuzzy match
    for key, fund in MOCK_FUNDS.items():
        if fund_id.lower().replace("-", " ") in key.replace("-", " "):
            return {**fund, "source": "mock"}

    raise HTTPException(
        status_code=404,
        detail={
            "error": "fund_not_found",
            "fund_id": fund_id,
            "available_examples": list(MOCK_FUNDS.keys()),
        },
    )


@router.get("/fund/{fund_id}/performance")
async def get_fund_performance(fund_id: str = Path(...)):
    """Quarterly performance time series for a fund."""
    # Try upstream
    try:
        data = await proxy_get(
            "/api/v1/funds/performance",
            params={"query": fund_id.replace("-", " "), "limit": 5},
        )
        if data and isinstance(data, dict) and data.get("results"):
            return {"fund_id": fund_id, "performance": data["results"], "source": "upstream"}
    except UpstreamError:
        pass

    fund_key = fund_id.lower().strip()
    fund = MOCK_FUNDS.get(fund_key)
    if not fund:
        raise HTTPException(status_code=404, detail={"error": "fund_not_found", "fund_id": fund_id})

    vintage = fund["vintage"]
    irr = fund.get("irr_net")
    return {
        "fund": fund["name"],
        "gp": fund["gp"],
        "vintage": vintage,
        "quarterly_performance": [
            {
                "quarter": f"{vintage}Q{q}",
                "irr_net": round(irr * (0.3 + i * 0.15), 1) if irr else None,
                "tvpi": round(1.0 + i * 0.05, 2),
            }
            for i, q in enumerate([1, 2, 3, 4], 1)
        ],
        "source": "mock",
    }
