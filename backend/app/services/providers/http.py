"""Small JSON HTTP helper for optional enrichment providers."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

MAX_RESPONSE_BYTES = 2_000_000
DEFAULT_TIMEOUT_SECONDS = 8.0
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36 KotobaEverywhere/0.1"
)


class ProviderHTTPError(RuntimeError):
    """Raised when an enrichment provider cannot be reached or parsed."""


def _timeout() -> float:
    raw = os.environ.get("KOTOBA_PROVIDER_TIMEOUT")
    if not raw:
        return DEFAULT_TIMEOUT_SECONDS
    try:
        return min(max(float(raw), 1.0), 30.0)
    except ValueError:
        return DEFAULT_TIMEOUT_SECONDS


def fetch_json(
    url: str,
    *,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> Any:
    body = None
    request_headers = {
        "Accept": "application/json",
        "User-Agent": DEFAULT_USER_AGENT,
    }
    if payload is not None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request_headers["Content-Type"] = "application/json; charset=utf-8"
    if headers:
        request_headers.update(headers)

    request = urllib.request.Request(
        url,
        data=body,
        headers=request_headers,
        method=method.upper(),
    )
    try:
        with urllib.request.urlopen(request, timeout=_timeout()) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except urllib.error.HTTPError as exc:
        detail = exc.read(500).decode("utf-8", errors="replace")
        raise ProviderHTTPError(
            f"Provider returned HTTP {exc.code}: {detail}"
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ProviderHTTPError(f"Provider request failed: {exc}") from exc

    if len(raw) > MAX_RESPONSE_BYTES:
        raise ProviderHTTPError("Provider response exceeded the size limit")
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProviderHTTPError("Provider returned invalid JSON") from exc
