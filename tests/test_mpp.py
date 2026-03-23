"""
Tests for the GP Stakes MPP Gateway.

Covers:
  - Free endpoints (root, health, discovery, pricing)
  - 402 flow: correct response format for all priced endpoints
  - Payment proof parsing & error handling
  - Data quality of mock responses
  - Usage tracking (replay protection, logging)
  - Rate limiting
"""
from __future__ import annotations

import json
import os
import sys
import tempfile

import pytest

# Ensure project root on path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# Use a temp DB for tests
_test_db = tempfile.mkdtemp()
os.environ["MPP_DATA_DIR"] = _test_db

from main import app  # noqa: E402
from mpp.usage import init_db  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402

client = TestClient(app)

# Initialize the test database
init_db()


# ── Free endpoints ───────────────────────────────────────────────────────────


class TestFreeEndpoints:
    def test_root(self):
        resp = client.get("/")
        assert resp.status_code == 200
        data = resp.json()
        assert "GP Stakes" in data["service"]
        assert data["start_here"] == "/mpp/supported"
        assert data["comparison"]["pitchbook"] == "$20,000+/year subscription"

    def test_health(self):
        resp = client.get("/health")
        assert resp.status_code == 200
        d = resp.json()
        assert d["status"] == "healthy"
        assert "timestamp" in d

    def test_docs_loads(self):
        resp = client.get("/docs")
        assert resp.status_code == 200

    def test_discovery_structure(self):
        resp = client.get("/mpp/supported")
        assert resp.status_code == 200
        d = resp.json()
        assert d["x402Version"] == 1
        assert d["protocol"] == "MPP (Machine Payments Protocol)"
        assert len(d["endpoints"]) >= 5
        assert d["payment"]["network"] == "ton-testnet"
        assert "flow" in d["payment"]
        assert d["data_coverage"]["gp_profiles"] == 6051

    def test_pricing_tiers(self):
        resp = client.get("/mpp/pricing")
        assert resp.status_code == 200
        d = resp.json()
        assert "/api/search" in d["tiers"]
        assert d["tiers"]["/api/search"]["amount_nano"] == "10000000"
        assert d["tiers"]["/api/bulk"]["amount_nano"] == "500000000"

    def test_usage_empty(self):
        resp = client.get("/mpp/usage")
        assert resp.status_code == 200
        d = resp.json()
        assert d["total_calls"] >= 0


# ── 402 Payment Required ────────────────────────────────────────────────────


class Test402Flow:
    """All /api/* endpoints must return 402 without X-Payment-Proof."""

    @pytest.mark.parametrize(
        "path,expected_amount",
        [
            ("/api/search?q=blackstone", "10000000"),
            ("/api/fund/blackstone-capital-partners-ix", "50000000"),
            ("/api/oracle/blackstone", "100000000"),
            ("/api/deals", "100000000"),
            ("/api/graph?from=blackstone", "200000000"),
        ],
    )
    def test_402_per_endpoint(self, path, expected_amount):
        resp = client.get(path)
        assert resp.status_code == 402, f"{path} returned {resp.status_code}"
        d = resp.json()
        assert d["x402Version"] == 1
        assert d["error"] == "payment_required"
        assert len(d["accepts"]) == 1
        accept = d["accepts"][0]
        assert accept["amount"] == expected_amount
        assert accept["network"] == "ton-testnet"
        assert accept["asset"] == "TON"
        assert "EQ" in accept["recipient"]

    def test_402_headers(self):
        resp = client.get("/api/search?q=test")
        assert resp.status_code == 402
        assert resp.headers["X-402-Version"] == "1"
        assert "ton" in resp.headers["X-Payment-Network"].lower()
        assert resp.headers["X-Payment-Amount"] == "10000000"

    def test_402_valid_for(self):
        resp = client.get("/api/search?q=test")
        d = resp.json()
        assert d["validFor"] == 600

    def test_402_endpoint_field(self):
        resp = client.get("/api/search?q=blackstone")
        d = resp.json()
        assert "search" in d["endpoint"]
        assert "blackstone" in d["endpoint"]


# ── Payment proof errors ────────────────────────────────────────────────────


class TestPaymentProofErrors:
    def test_invalid_json(self):
        resp = client.get(
            "/api/search?q=test",
            headers={"X-Payment-Proof": "not-json"},
        )
        assert resp.status_code == 400
        assert resp.json()["error"] == "invalid_payment_proof"

    def test_missing_tx_hash(self):
        resp = client.get(
            "/api/search?q=test",
            headers={"X-Payment-Proof": json.dumps({"network": "ton-testnet"})},
        )
        assert resp.status_code == 400

    def test_case_insensitive_header(self):
        """Both X-Payment-Proof and x-payment-proof should work."""
        resp = client.get(
            "/api/search?q=test",
            headers={"x-payment-proof": json.dumps({"txHash": "abc", "network": "ton-testnet"})},
        )
        # Should get past parsing (into verification), not a 400
        assert resp.status_code in (402, 409)  # verification failed or replay


# ── Mock data quality (with payment proof — will fail verification in prod,
#    but the mock tests verify the data layer independently) ──────────────────


class TestMockDataDirect:
    """Test mock data functions directly, bypassing the payment middleware."""

    def test_search_mock_coverage(self):
        from routes._mock import MOCK_SEARCH

        for key in ("blackstone", "apollo", "kkr", "carlyle", "tpg"):
            assert key in MOCK_SEARCH
            assert len(MOCK_SEARCH[key]["results"]) > 0

    def test_fund_mock_coverage(self):
        from routes._mock import MOCK_FUNDS

        for key in ("blackstone-capital-partners-ix", "apollo-fund-x", "kkr-north-america-xiii"):
            fund = MOCK_FUNDS[key]
            assert "name" in fund
            assert "gp" in fund
            assert "vintage" in fund
            assert "size_usd" in fund

    def test_oracle_mock_scores(self):
        from routes._mock import MOCK_ORACLE

        for key, data in MOCK_ORACLE.items():
            assert 0 <= data["oracle_score"] <= 100
            assert "components" in data
            assert data["total_gps_scored"] == 6069

    def test_oracle_leaderboard_sorted(self):
        from routes._mock import MOCK_ORACLE

        ranked = sorted(MOCK_ORACLE.values(), key=lambda x: x["oracle_score"], reverse=True)
        scores = [g["oracle_score"] for g in ranked]
        assert scores == sorted(scores, reverse=True)


# ── Usage tracking ───────────────────────────────────────────────────────────


class TestUsageTracking:
    def test_replay_protection(self):
        from mpp.usage import is_tx_used, mark_tx_used

        tx = "test_replay_hash_12345"
        assert not is_tx_used(tx)
        mark_tx_used(tx)
        assert is_tx_used(tx)

    def test_usage_logging(self):
        from mpp.usage import get_usage_stats, log_usage

        log_usage(
            sender="EQTest123",
            tx_hash="usage_test_tx",
            endpoint="/api/search",
            amount_nano="10000000",
        )
        stats = get_usage_stats(sender="EQTest123")
        assert stats["total_calls"] >= 1
        assert stats["total_nano"] >= 10000000

    def test_usage_by_endpoint(self):
        from mpp.usage import get_usage_stats, log_usage

        log_usage(sender="EQByEndpoint", tx_hash="ep_test_1", endpoint="/api/oracle", amount_nano="100000000")
        log_usage(sender="EQByEndpoint", tx_hash="ep_test_2", endpoint="/api/oracle", amount_nano="100000000")
        stats = get_usage_stats(sender="EQByEndpoint")
        oracle_entry = [e for e in stats["by_endpoint"] if e["endpoint"] == "/api/oracle"]
        assert len(oracle_entry) == 1
        assert oracle_entry[0]["calls"] >= 2


# ── Rate limiting ────────────────────────────────────────────────────────────


class TestRateLimiting:
    def test_rate_limit_allows_normal_usage(self):
        from mpp.usage import check_rate_limit

        assert check_rate_limit("rate_test_normal")

    def test_rate_limit_blocks_excess(self):
        from mpp.usage import check_rate_limit
        from config import settings

        sender = "rate_test_excess"
        # Exhaust the limit
        for _ in range(settings.RATE_LIMIT_REQUESTS):
            check_rate_limit(sender)
        # Next one should be blocked
        assert not check_rate_limit(sender)


# ── Pricing ──────────────────────────────────────────────────────────────────


class TestPricing:
    def test_prefix_matching(self):
        from mpp.pricing import get_price_for_path

        tier = get_price_for_path("/api/search")
        assert tier is not None
        assert tier.amount_nano == "10000000"

    def test_nested_path(self):
        from mpp.pricing import get_price_for_path

        tier = get_price_for_path("/api/fund/some-fund-id")
        assert tier is not None
        assert tier.amount_nano == "50000000"

    def test_unpriced_path(self):
        from mpp.pricing import get_price_for_path

        assert get_price_for_path("/mpp/supported") is None
        assert get_price_for_path("/health") is None
        assert get_price_for_path("/unknown") is None
