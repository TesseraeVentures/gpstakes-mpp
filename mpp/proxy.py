"""
Upstream proxy — forwards requests to the GP Stakes FastAPI at localhost:8000.

Handles:
  - Path rewriting (MPP /api/* → upstream /api/v1/*)
  - Auth header injection
  - Timeout + error wrapping
  - Fallback to mock data when upstream is unavailable
"""
from __future__ import annotations

import logging
from typing import Any, Dict, Optional

import httpx

from config import settings

logger = logging.getLogger("mpp.proxy")

_client: Optional[httpx.AsyncClient] = None


def _get_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(
            base_url=settings.UPSTREAM_URL,
            timeout=settings.UPSTREAM_TIMEOUT,
        )
    return _client


async def close_client() -> None:
    global _client
    if _client and not _client.is_closed:
        await _client.aclose()
        _client = None


class UpstreamError(Exception):
    """Raised when the upstream API returns an error or is unreachable."""

    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


async def proxy_get(
    path: str,
    params: Optional[Dict[str, Any]] = None,
    headers: Optional[Dict[str, str]] = None,
) -> Optional[Any]:
    """
    GET request to the upstream API.

    Returns the JSON response body, or None if the upstream is unreachable.
    Raises UpstreamError if the upstream returns a non-2xx status.
    """
    client = _get_client()
    req_headers = dict(headers or {})

    try:
        resp = await client.get(path, params=params, headers=req_headers)
    except (httpx.ConnectError, httpx.TimeoutException) as exc:
        logger.warning("Upstream unreachable for %s: %s", path, exc)
        return None
    except Exception as exc:
        logger.error("Upstream error for %s: %s", path, exc)
        return None

    if resp.status_code == 200:
        try:
            return resp.json()
        except Exception:
            return resp.text

    if resp.status_code == 404:
        return None

    # Non-2xx, non-404: propagate as error
    detail = resp.text[:500] if resp.text else f"HTTP {resp.status_code}"
    logger.warning("Upstream %s returned %d: %s", path, resp.status_code, detail[:200])
    raise UpstreamError(resp.status_code, detail)


async def proxy_post(
    path: str,
    json_body: Optional[Dict[str, Any]] = None,
    headers: Optional[Dict[str, str]] = None,
) -> Optional[Any]:
    """POST request to the upstream API."""
    client = _get_client()
    req_headers = dict(headers or {})

    try:
        resp = await client.post(path, json=json_body, headers=req_headers)
    except (httpx.ConnectError, httpx.TimeoutException) as exc:
        logger.warning("Upstream unreachable for POST %s: %s", path, exc)
        return None
    except Exception as exc:
        logger.error("Upstream error for POST %s: %s", path, exc)
        return None

    if resp.status_code in (200, 201):
        try:
            return resp.json()
        except Exception:
            return resp.text

    if resp.status_code == 404:
        return None

    detail = resp.text[:500] if resp.text else f"HTTP {resp.status_code}"
    raise UpstreamError(resp.status_code, detail)
