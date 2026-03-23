"""
Oracle score endpoint — proxies to upstream /api/v1/oracle/*.

GET /api/oracle/{gp_name}
GET /api/oracle  (leaderboard)
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Path, Query

from mpp.proxy import UpstreamError, proxy_get
from routes._mock import MOCK_ORACLE

router = APIRouter(prefix="/api", tags=["Oracle Scores"])


@router.get("/oracle/{gp_name}")
async def get_oracle_score(gp_name: str = Path(..., description="GP name or slug")):
    """
    Oracle quality score for a GP — component breakdown, rank, percentile.
    Computed across 6,069 GPs.
    """
    # Try upstream
    try:
        data = await proxy_get(f"/api/v1/oracle/score/{gp_name}")
        if data is not None:
            return {**data, "source": "upstream"} if isinstance(data, dict) else data
    except UpstreamError as exc:
        if exc.status_code >= 500:
            raise HTTPException(status_code=502, detail="Upstream service error")

    # Also try the health endpoint on upstream
    try:
        data = await proxy_get(f"/api/v1/oracle/health/{gp_name}")
        if data is not None:
            return {**data, "source": "upstream"} if isinstance(data, dict) else data
    except UpstreamError:
        pass

    # Mock fallback
    key = gp_name.lower().strip().replace(" ", "-").replace("&", "").replace(".", "")
    for mock_key, data in MOCK_ORACLE.items():
        if mock_key in key or key in mock_key:
            return {**data, "source": "mock"}

    raise HTTPException(
        status_code=404,
        detail={
            "error": "gp_not_found",
            "gp_name": gp_name,
            "available_examples": list(MOCK_ORACLE.keys()),
        },
    )


@router.get("/oracle")
async def oracle_leaderboard(
    limit: int = Query(10, ge=1, le=50),
    min_score: Optional[int] = Query(None, ge=0, le=100),
):
    """Top GPs ranked by Oracle score."""
    # Try upstream leaderboard
    try:
        data = await proxy_get("/api/v1/oracle/leaderboard", params={"limit": limit})
        if data is not None:
            return data
    except UpstreamError:
        pass

    ranked = sorted(MOCK_ORACLE.values(), key=lambda x: x["oracle_score"], reverse=True)
    if min_score is not None:
        ranked = [g for g in ranked if g["oracle_score"] >= min_score]
    return {
        "leaderboard": ranked[:limit],
        "total_gps_scored": 6069,
        "source": "mock",
    }
