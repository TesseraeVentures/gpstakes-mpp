"""
Mock data for demo/fallback when upstream is unavailable.

This module contains representative (not real) data for the top GPs.
All values are illustrative — sourced from public disclosures and estimates.
"""
from __future__ import annotations

# ── Search ───────────────────────────────────────────────────────────────────

MOCK_SEARCH = {
    "blackstone": {
        "results": [
            {"name": "Blackstone Inc.", "type": "gp", "aum": "$1.1T", "hq": "New York, NY", "founded": 1985, "oracle_score": 92, "strategies": ["Buyout", "Real Estate", "Credit", "Infrastructure"], "team_size": 4700},
            {"name": "Blackstone Real Estate Partners X", "type": "fund", "vintage": 2022, "size": "$30.4B", "strategy": "Real Estate", "status": "Investing", "irr_net": 14.2},
            {"name": "Blackstone Capital Partners IX", "type": "fund", "vintage": 2023, "size": "$21.0B", "strategy": "Buyout", "status": "Investing", "irr_net": 18.5},
            {"name": "Blackstone Credit & Insurance", "type": "fund", "vintage": 2021, "size": "$8.2B", "strategy": "Credit", "status": "Harvesting"},
            {"name": "Jonathan Gray", "type": "person", "role": "President & COO", "firm": "Blackstone Inc.", "tenure_years": 32},
        ],
    },
    "apollo": {
        "results": [
            {"name": "Apollo Global Management", "type": "gp", "aum": "$671B", "hq": "New York, NY", "founded": 1990, "oracle_score": 88, "strategies": ["Buyout", "Credit", "Real Assets"], "team_size": 2800},
            {"name": "Apollo Fund X", "type": "fund", "vintage": 2024, "size": "$25.0B", "strategy": "Buyout", "status": "Fundraising"},
            {"name": "Marc Rowan", "type": "person", "role": "CEO", "firm": "Apollo Global Management", "tenure_years": 34},
        ],
    },
    "kkr": {
        "results": [
            {"name": "KKR & Co. Inc.", "type": "gp", "aum": "$553B", "hq": "New York, NY", "founded": 1976, "oracle_score": 90, "strategies": ["Buyout", "Infrastructure", "Real Estate", "Credit"], "team_size": 2400},
            {"name": "KKR North America Fund XIII", "type": "fund", "vintage": 2023, "size": "$18.4B", "strategy": "Buyout", "status": "Investing", "irr_net": 16.8},
        ],
    },
    "carlyle": {
        "results": [
            {"name": "The Carlyle Group", "type": "gp", "aum": "$426B", "hq": "Washington, DC", "founded": 1987, "oracle_score": 85, "strategies": ["Buyout", "Credit", "Real Assets", "Solutions"], "team_size": 2200},
        ],
    },
    "tpg": {
        "results": [
            {"name": "TPG Inc.", "type": "gp", "aum": "$222B", "hq": "Fort Worth, TX", "founded": 1992, "oracle_score": 82, "strategies": ["Buyout", "Growth", "Impact", "Real Estate"], "team_size": 1500},
        ],
    },
}

# ── Fund Performance ─────────────────────────────────────────────────────────

MOCK_FUNDS = {
    "blackstone-capital-partners-ix": {
        "id": "blackstone-capital-partners-ix",
        "name": "Blackstone Capital Partners IX",
        "gp": "Blackstone Inc.",
        "vintage": 2023,
        "size_usd": 21_000_000_000,
        "strategy": "Buyout",
        "geography": "North America",
        "status": "Investing",
        "irr_net": 18.5,
        "irr_gross": 23.1,
        "tvpi": 1.4,
        "dpi": 0.3,
        "rvpi": 1.1,
        "called_pct": 42.0,
        "team_size": 245,
        "deals_count": 15,
        "top_sectors": ["Technology", "Healthcare", "Financial Services"],
        "benchmark_quartile": 1,
        "pme_sp500": 1.28,
    },
    "blackstone-real-estate-x": {
        "id": "blackstone-real-estate-x",
        "name": "Blackstone Real Estate Partners X",
        "gp": "Blackstone Inc.",
        "vintage": 2022,
        "size_usd": 30_400_000_000,
        "strategy": "Real Estate",
        "geography": "Global",
        "status": "Investing",
        "irr_net": 14.2,
        "irr_gross": 18.7,
        "tvpi": 1.25,
        "dpi": 0.15,
        "rvpi": 1.10,
        "called_pct": 55.0,
        "team_size": 380,
        "deals_count": 42,
        "top_sectors": ["Logistics", "Data Centers", "Student Housing"],
        "benchmark_quartile": 1,
        "pme_sp500": 1.15,
    },
    "apollo-fund-x": {
        "id": "apollo-fund-x",
        "name": "Apollo Fund X",
        "gp": "Apollo Global Management",
        "vintage": 2024,
        "size_usd": 25_000_000_000,
        "strategy": "Buyout",
        "geography": "Global",
        "status": "Fundraising",
        "irr_net": None,
        "tvpi": 1.0,
        "dpi": 0.0,
        "called_pct": 8.0,
        "team_size": 190,
        "deals_count": 2,
        "top_sectors": ["Services", "Chemicals", "Media"],
    },
    "kkr-north-america-xiii": {
        "id": "kkr-north-america-xiii",
        "name": "KKR North America Fund XIII",
        "gp": "KKR & Co. Inc.",
        "vintage": 2023,
        "size_usd": 18_400_000_000,
        "strategy": "Buyout",
        "geography": "North America",
        "status": "Investing",
        "irr_net": 16.8,
        "irr_gross": 21.4,
        "tvpi": 1.3,
        "dpi": 0.2,
        "rvpi": 1.1,
        "called_pct": 35.0,
        "team_size": 160,
        "deals_count": 11,
        "top_sectors": ["Healthcare", "Technology", "Industrials"],
        "benchmark_quartile": 1,
        "pme_sp500": 1.22,
    },
    "carlyle-partners-viii": {
        "id": "carlyle-partners-viii",
        "name": "Carlyle Partners VIII",
        "gp": "The Carlyle Group",
        "vintage": 2022,
        "size_usd": 22_000_000_000,
        "strategy": "Buyout",
        "geography": "North America",
        "status": "Investing",
        "irr_net": 15.1,
        "irr_gross": 19.8,
        "tvpi": 1.35,
        "dpi": 0.25,
        "rvpi": 1.10,
        "called_pct": 60.0,
        "team_size": 175,
        "deals_count": 18,
        "top_sectors": ["Aerospace & Defense", "Technology", "Consumer"],
    },
}

# ── Oracle Scores ────────────────────────────────────────────────────────────

MOCK_ORACLE = {
    "blackstone": {
        "gp": "Blackstone Inc.",
        "oracle_score": 92,
        "components": {
            "track_record": 95, "team_stability": 88, "fundraising_pace": 94,
            "co_investment_quality": 91, "operational_value_add": 93,
            "esg_integration": 86, "transparency": 89,
        },
        "rank": 3, "percentile": 99.5, "total_gps_scored": 6069,
        "trend": "stable", "last_updated": "2026-03-15",
    },
    "apollo": {
        "gp": "Apollo Global Management",
        "oracle_score": 88,
        "components": {
            "track_record": 91, "team_stability": 82, "fundraising_pace": 90,
            "co_investment_quality": 87, "operational_value_add": 89,
            "esg_integration": 78, "transparency": 85,
        },
        "rank": 8, "percentile": 98.7, "total_gps_scored": 6069,
        "trend": "improving", "last_updated": "2026-03-15",
    },
    "kkr": {
        "gp": "KKR & Co. Inc.",
        "oracle_score": 90,
        "components": {
            "track_record": 93, "team_stability": 90, "fundraising_pace": 88,
            "co_investment_quality": 89, "operational_value_add": 91,
            "esg_integration": 84, "transparency": 90,
        },
        "rank": 5, "percentile": 99.2, "total_gps_scored": 6069,
        "trend": "stable", "last_updated": "2026-03-15",
    },
    "carlyle": {
        "gp": "The Carlyle Group",
        "oracle_score": 85,
        "components": {
            "track_record": 87, "team_stability": 79, "fundraising_pace": 86,
            "co_investment_quality": 84, "operational_value_add": 86,
            "esg_integration": 82, "transparency": 88,
        },
        "rank": 12, "percentile": 98.0, "total_gps_scored": 6069,
        "trend": "declining", "last_updated": "2026-03-15",
    },
    "tpg": {
        "gp": "TPG Inc.",
        "oracle_score": 82,
        "components": {
            "track_record": 84, "team_stability": 80, "fundraising_pace": 83,
            "co_investment_quality": 81, "operational_value_add": 82,
            "esg_integration": 88, "transparency": 79,
        },
        "rank": 18, "percentile": 97.0, "total_gps_scored": 6069,
        "trend": "improving", "last_updated": "2026-03-15",
    },
    "warburg-pincus": {
        "gp": "Warburg Pincus",
        "oracle_score": 86,
        "components": {
            "track_record": 88, "team_stability": 85, "fundraising_pace": 84,
            "co_investment_quality": 86, "operational_value_add": 87,
            "esg_integration": 80, "transparency": 86,
        },
        "rank": 10, "percentile": 98.4, "total_gps_scored": 6069,
        "trend": "stable", "last_updated": "2026-03-15",
    },
}

# ── Deals ────────────────────────────────────────────────────────────────────

MOCK_GP_STAKES = [
    {"id": "dyal-vista-2020", "type": "gp_stake", "buyer": "Blue Owl Capital (Dyal)", "target_gp": "Vista Equity Partners", "stake_pct": 5.0, "implied_valuation_usd": 16_000_000_000, "date": "2020-09-15", "status": "Completed", "fund_aum_at_close": "$73B"},
    {"id": "petershill-accel-2021", "type": "gp_stake", "buyer": "Goldman Sachs (Petershill)", "target_gp": "Accel-KKR", "stake_pct": 15.0, "implied_valuation_usd": 2_400_000_000, "date": "2021-03-22", "status": "Completed", "fund_aum_at_close": "$13B"},
    {"id": "arctos-francisco-2023", "type": "gp_stake", "buyer": "Arctos Partners", "target_gp": "Francisco Partners", "stake_pct": 8.0, "implied_valuation_usd": 5_600_000_000, "date": "2023-06-10", "status": "Completed", "fund_aum_at_close": "$45B"},
    {"id": "blueowl-gip-2024", "type": "gp_stake", "buyer": "Blue Owl Capital", "target_gp": "Global Infrastructure Partners", "stake_pct": 12.5, "implied_valuation_usd": 12_500_000_000, "date": "2024-01-18", "status": "Pending", "fund_aum_at_close": "$100B"},
]

MOCK_BDC = [
    {"id": "bdc-arcc", "bdc_name": "Ares Capital Corporation", "ticker": "ARCC", "total_assets_usd": 23_700_000_000, "nav_per_share": 19.24, "dividend_yield_pct": 9.8, "portfolio_companies": 490, "non_accrual_pct": 1.2, "investment_grade_pct": 68, "weighted_avg_yield": 11.5, "quarter": "2025Q4"},
    {"id": "bdc-obdc", "bdc_name": "Blue Owl Capital Corporation", "ticker": "OBDC", "total_assets_usd": 13_200_000_000, "nav_per_share": 15.61, "dividend_yield_pct": 10.2, "portfolio_companies": 215, "non_accrual_pct": 0.8, "investment_grade_pct": 72, "weighted_avg_yield": 12.1, "quarter": "2025Q4"},
    {"id": "bdc-gbdc", "bdc_name": "Golub Capital BDC", "ticker": "GBDC", "total_assets_usd": 7_800_000_000, "nav_per_share": 14.88, "dividend_yield_pct": 11.1, "portfolio_companies": 340, "non_accrual_pct": 1.5, "investment_grade_pct": 65, "weighted_avg_yield": 10.8, "quarter": "2025Q4"},
]

# ── Knowledge Graph ──────────────────────────────────────────────────────────

MOCK_GRAPH = {
    "blackstone": {
        "entity": "Blackstone Inc.",
        "type": "gp",
        "edges": [
            {"relation": "co-invested-with", "target": "Apollo Global Management", "context": "Medline Industries ($34B, 2021)"},
            {"relation": "co-invested-with", "target": "Carlyle Group", "context": "Refinitiv ($27B, 2018)"},
            {"relation": "co-invested-with", "target": "Hellman & Friedman", "context": "Ultimate Software ($11B, 2019)"},
            {"relation": "competes-with", "target": "KKR & Co.", "context": "Large-cap buyout, $15B+ deals"},
            {"relation": "competes-with", "target": "Apollo Global Management", "context": "Credit & insurance strategies"},
            {"relation": "hired-from", "target": "Goldman Sachs", "context": "12 senior hires since 2020"},
            {"relation": "hired-from", "target": "Morgan Stanley", "context": "8 senior hires since 2020"},
            {"relation": "sec-adviser", "target": "SEC CRD# 149382", "context": "Registered Investment Adviser"},
        ],
    },
    "apollo": {
        "entity": "Apollo Global Management",
        "type": "gp",
        "edges": [
            {"relation": "co-invested-with", "target": "Blackstone Inc.", "context": "Medline Industries ($34B, 2021)"},
            {"relation": "co-invested-with", "target": "Silver Lake Partners", "context": "Yahoo ($5B, 2021)"},
            {"relation": "acquired", "target": "Athene Holding", "context": "Merger ($11B, 2022)"},
            {"relation": "competes-with", "target": "Ares Management", "context": "Direct lending market"},
            {"relation": "sec-adviser", "target": "SEC CRD# 135937", "context": "Registered Investment Adviser"},
        ],
    },
    "kkr": {
        "entity": "KKR & Co. Inc.",
        "type": "gp",
        "edges": [
            {"relation": "co-invested-with", "target": "Global Infrastructure Partners", "context": "T-Mobile towers ($4.1B, 2022)"},
            {"relation": "co-invested-with", "target": "Warburg Pincus", "context": "Internet Brands ($1.2B, 2020)"},
            {"relation": "acquired", "target": "Global Atlantic Financial Group", "context": "$4.7B acquisition (2024)"},
            {"relation": "competes-with", "target": "Blackstone Inc.", "context": "Large-cap buyout"},
        ],
    },
}
