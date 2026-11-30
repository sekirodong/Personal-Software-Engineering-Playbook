"""Third-party API client with TLS and bounded timeouts (SEC-009)."""
from __future__ import annotations

import json
import urllib.error
import urllib.request

MAX_RESPONSE_BYTES = 1_000_000


class ApiError(RuntimeError):
    pass


def fetch_profile(api_base: str, api_key: str, user_id: int, timeout: float = 5.0) -> dict:
    if not api_base.startswith("https://"):
        raise ApiError("refusing plaintext HTTP for third-party API")
    url = f"{api_base}/users/{user_id}"
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {api_key}"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - https enforced above
            payload = response.read(MAX_RESPONSE_BYTES + 1)
    except urllib.error.HTTPError as exc:
        raise ApiError(f"upstream error: {exc.code}") from exc
    except OSError as exc:
        raise ApiError(f"upstream unavailable: {exc}") from exc
    if len(payload) > MAX_RESPONSE_BYTES:
        raise ApiError("upstream response too large")
    try:
        data = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ApiError("upstream returned invalid JSON") from exc
    if not isinstance(data, dict):
        raise ApiError("upstream returned unexpected payload")
    return data
