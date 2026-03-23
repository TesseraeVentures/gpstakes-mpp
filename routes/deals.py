"""
Deals endpoint — GP stakes deals and BDC positions.

GET /api/deals?gp=<name>&type=<gp_stake|bdc>&limit=<n>
GET /api/deals/{deal_id}
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Path, Query

from mpp.proxy import UpstreamError, proxy_get
from routes._mock import MOCK_BDC, MOCK_GP_STAKES

router = APIRouter(prefix="/api", tags=["Deals"])


@router.get("/deals")
async def list_deals(
    gp: Optional[str] = Query(None, description="Filter by GP name"),
    type: Optional[str] = Query(None, description="gp_stake or bdc"),
    limit: int = Query(20, ge=1, le=100),
):
    """
    GP stakes deals (128) and BDC positions (23,238).
    """
    # Try upstream
    try:
        data = await proxy_get("/api/v1/deals/", params={"limit": limit})
        if data is not None:
            return data
    except UpstreamError as exc:
        if exc.status_code >= 500:
            raise HTTPException(status_code=502, detail="Upstream service error")

    # Mock
    results = []
    if type != "bdc":
        deals = MOCK_GP_STAKES
        if gp:
            gp_lower = gp.lower()
            deals = [d for d in deals if gp_lower in d.get("target_gp", "").lower() or gp_lower in d.get("buyer", "").lower()]
        results.extend(deals)
    if type != "gp_stake":
        results.extend(MOCK_BDC)

    return {
        "total": len(results),
        "results": results[:limit],
        "coverage": {"gp_stakes_deals": 128, "bdc_positions": 23238},
        "source": "mock",
    }


@router.get("/deals/{deal_id}")
async def get_deal(deal_id: str = Path(...)):
    """Details for a specific deal or BDC position."""
    for deal in MOCK_GP_STAKES + MOCK_BDC:
        if deal["id"] == deal_id:
            return {**deal, "source": "mock"}
    raise HTTPException(status_code=404, detail={"error": "deal_not_found", "deal_id": deal_id})
