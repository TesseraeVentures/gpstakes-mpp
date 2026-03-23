"""
GP Stakes MPP Gateway
=====================

Production-grade Machine Payments Protocol gateway for GP Stakes private markets data.
AI agents pay per-API-call in TON to access fund performance, GP oracle scores,
deal data, and knowledge graph queries.

Run:
    uvicorn main:app --host 0.0.0.0 --port 8800
"""
from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from mpp.middleware import MPPPaymentMiddleware
from mpp.usage import init_db
from routes import discovery, search, fund_data, oracle, deals, graph

# ── Logging ──────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(name)-20s %(levelname)-5s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("gpstakes-mpp")

# ── Lifespan ─────────────────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    logger.info(
        "GP Stakes MPP Gateway started on port %d | network=%s | recipient=%s",
        settings.PORT,
        settings.TON_NETWORK,
        settings.TON_RECIPIENT,
    )
    yield
    from mpp.proxy import close_client as close_proxy
    from mpp.verify import close_client as close_verify
    await close_proxy()
    await close_verify()
    logger.info("GP Stakes MPP Gateway stopped")


# ── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="GP Stakes MPP — Private Markets Data for AI Agents",
    description=(
        "Pay-per-call access to private markets intelligence via TON. "
        "6,051 GP profiles · 8,822 fund records · 6,069 Oracle scores · "
        "128 GP stakes deals · 23,238 BDC positions.\n\n"
        "Start with `GET /mpp/supported` to see endpoints and pricing."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── CORS ─────────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[
        "X-402-Version", "X-Payment-Network", "X-Payment-Recipient",
        "X-Payment-Amount", "X-Payment-Status", "X-Payment-Tx",
    ],
)

# ── MPP Middleware ───────────────────────────────────────────────────────────

app.add_middleware(MPPPaymentMiddleware)

# ── Routes ───────────────────────────────────────────────────────────────────

app.include_router(discovery.router)
app.include_router(search.router)
app.include_router(fund_data.router)
app.include_router(oracle.router)
app.include_router(deals.router)
app.include_router(graph.router)

# ── Root & Health ────────────────────────────────────────────────────────────


@app.get("/", tags=["Meta"])
async def root():
    """Landing page — directs agents to the discovery endpoint."""
    return {
        "service": "GP Stakes MPP Gateway",
        "version": "1.0.0",
        "description": "Private markets data for AI agents — pay per call in TON",
        "start_here": "/mpp/supported",
        "docs": "/docs",
        "pricing": "/mpp/pricing",
        "data_assets": {
            "gp_profiles": 6051,
            "fund_performance_records": 8822,
            "oracle_scores": 6069,
            "gp_stakes_deals": 128,
            "bdc_positions": 23238,
            "team_members": 27934,
            "re_transactions": 165539,
        },
        "comparison": {
            "pitchbook": "$20,000+/year subscription",
            "preqin": "$15,000+/year subscription",
            "gp_stakes_mpp": "0.01–0.5 TON per call (~$0.02–$1.00)",
        },
    }


@app.get("/health", tags=["Meta"])
async def health():
    return {
        "status": "healthy",
        "timestamp": int(time.time()),
        "network": settings.TON_NETWORK,
        "recipient": settings.TON_RECIPIENT,
    }


# ── Request timing ───────────────────────────────────────────────────────────


@app.middleware("http")
async def request_timing(request: Request, call_next):
    start = time.monotonic()
    response = await call_next(request)
    ms = (time.monotonic() - start) * 1000
    response.headers["X-Response-Time"] = f"{ms:.0f}ms"
    logger.info(
        "%s %s → %d (%.0fms)",
        request.method,
        request.url.path,
        response.status_code,
        ms,
    )
    return response


# ── Entry point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT, log_level="info")
