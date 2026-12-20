"""Lightweight zero-dependency sliding-window rate limiter to protect Gemini & YouTube quotas."""

import threading
import time
from fastapi import HTTPException, Request

_lock = threading.Lock()
_buckets: dict[str, list[float]] = {}


def enforce_rate_limit(request: Request, action: str, max_requests: int, window_seconds: int) -> None:
    client_ip = (request.headers.get("x-forwarded-for") or "").split(",")[0].strip()
    if not client_ip:
        client_ip = request.client.host if request.client else "unknown"

    bucket_key = f"{action}:{client_ip}"
    now = time.time()
    cutoff = now - window_seconds

    with _lock:
        hits = [t for t in _buckets.get(bucket_key, []) if t > cutoff]
        if len(hits) >= max_requests:
            raise HTTPException(
                status_code=429,
                detail=(
                    f"Too many requests for '{action}'. Please wait a moment and try again "
                    f"(limit: {max_requests} per {window_seconds}s)."
                ),
            )
        hits.append(now)
        _buckets[bucket_key] = hits
