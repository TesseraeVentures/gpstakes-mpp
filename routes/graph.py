"""
Knowledge graph endpoint — proxies to upstream /api/v1/graph/*.

GET /api/graph?from=<entity>&relation=<type>&depth=<n>
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from mpp.proxy import UpstreamError, proxy_get, proxy_post
from routes._mock import MOCK_GRAPH

router = APIRouter(prefix="/api", tags=["Knowledge Graph"])

AVAILABLE_RELATIONS = [
    "co-invested-with", "competes-with", "hired-from",
    "lp-in", "gp-stake-held-by", "sec-adviser", "acquired",
]


@router.get("/graph")
async def query_graph(
    entity: str = Query(..., alias="from", description="Starting entity"),
    relation: Optional[str] = Query(None, description="Relation type filter"),
    depth: int = Query(1, ge=1, le=3),
):
    """
    Traverse the GP Stakes knowledge graph.
    Relations: co-invested-with, competes-with, hired-from, lp-in, gp-stake-held-by, sec-adviser, acquired.
    """
    # Try upstream — Neo4j graph endpoint
    try:
        data = await proxy_get("/api/v1/graph/dump", params={"limit": 100})
        if data is not None:
            return {"entity": entity, "graph_data": data, "source": "upstream"}
    except UpstreamError:
        pass

    # Try upstream path query
    if relation == "co-invested-with":
        try:
            data = await proxy_post(
                "/api/v1/graph/path",
                json_body={"from_id": entity, "to_id": "any", "max_hops": depth},
            )
            if data is not None:
                return {"entity": entity, "paths": data, "source": "upstream"}
        except UpstreamError:
            pass

    # Mock fallback
    entity_lower = entity.lower().strip()
    for key, data in MOCK_GRAPH.items():
        if key in entity_lower or entity_lower in key:
            edges = data["edges"]
            if relation:
                edges = [e for e in edges if e["relation"] == relation]
            return {
                "entity": data["entity"],
                "type": data["type"],
                "depth": depth,
                "edges": edges,
                "edge_count": len(edges),
                "available_relations": sorted(set(e["relation"] for e in data["edges"])),
                "source": "mock",
            }

    return {
        "entity": entity,
        "edges": [],
        "edge_count": 0,
        "available_relations": AVAILABLE_RELATIONS,
        "note": "No graph data found. Try: blackstone, apollo, kkr",
        "source": "mock",
    }
