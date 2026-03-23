"""
Search endpoint — proxies to upstream /api/v1/search/ and /api/v1/directory/persons.

GET /api/search?q=<query>&type=<gp|fund|person>&limit=<n>
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from mpp.proxy import UpstreamError, proxy_get
from routes._mock import MOCK_SEARCH

router = APIRouter(prefix="/api", tags=["Search"])


@router.get("/search")
async def search(
    q: str = Query(..., min_length=1, description="Search query"),
    type: Optional[str] = Query(None, description="Filter: gp, fund, person"),
    limit: int = Query(20, ge=1, le=100),
):
    """
    Search GP Stakes directory — 6,051 GP profiles, 8,822 fund records, 27,934 team members.
    """
    # Try upstream search
    try:
        data = await proxy_get(
            "/api/v1/search/",
            params={"q": q, "limit": limit, "entity_type": type},
        )
        if data is not None:
            return {"query": q, "results": data, "source": "upstream"}
    except UpstreamError as exc:
        if exc.status_code >= 500:
            raise HTTPException(status_code=502, detail="Upstream service error")
        # For 4xx (auth etc), fall through to mock

    # Try upstream directory (persons)
    if type == "person" or type is None:
        try:
            person_data = await proxy_get(
                "/api/v1/directory/persons",
                params={"q": q, "page_size": limit},
            )
            if person_data is not None:
                return {"query": q, "results": person_data, "source": "upstream"}
        except UpstreamError:
            pass

    # Mock fallback
    return _mock_search(q, type, limit)


def _mock_search(q: str, type: Optional[str], limit: int) -> dict:
    query_lower = q.lower().strip()
    for key, data in MOCK_SEARCH.items():
        if key in query_lower:
            results = data["results"]
            if type:
                results = [r for r in results if r.get("type") == type]
            return {
                "query": q,
                "total": len(results),
                "results": results[:limit],
                "source": "mock",
            }
    return {
        "query": q,
        "total": 0,
        "results": [],
        "source": "mock",
        "note": "No mock data for this query. Try: blackstone, apollo, kkr, carlyle, tpg",
    }
