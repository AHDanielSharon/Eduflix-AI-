"""Two-tier TTL cache: fast in-memory + persistent SQLite/PostgreSQL table (survives restarts)."""

import threading
import time
from typing import Any

_lock = threading.Lock()
_store: dict[str, tuple[float, Any]] = {}


def cache_get(key: str) -> Any | None:
    now = time.time()
    # L1: fast in-memory lookup
    with _lock:
        entry = _store.get(key)
        if entry:
            expires_at, val = entry
            if now <= expires_at:
                return val
            _store.pop(key, None)

    # L2: persistent DB lookup (survives server restarts!)
    try:
        from app.database import SessionLocal
        from app.models import CacheEntry

        db = SessionLocal()
        try:
            row = db.get(CacheEntry, key[:400])
            if row and row.expires_at >= now:
                val = (row.value or {}).get("data")
                with _lock:
                    _store[key] = (row.expires_at, val)
                return val
            if row and row.expires_at < now:
                db.delete(row)
                db.commit()
        finally:
            db.close()
    except Exception:
        pass
    return None


def cache_set(key: str, value: Any, ttl_seconds: int = 3600) -> None:
    expires_at = time.time() + ttl_seconds
    with _lock:
        if len(_store) > 500:
            now = time.time()
            expired = [k for k, (exp, _) in _store.items() if now > exp]
            for k in expired:
                _store.pop(k, None)
        _store[key] = (expires_at, value)

    # Persist to DB asynchronously-safe without crashing callers if locked/unavailable
    try:
        from app.database import SessionLocal
        from app.models import CacheEntry

        db = SessionLocal()
        try:
            k = key[:400]
            existing = db.get(CacheEntry, k)
            payload = {"data": value}
            if existing:
                existing.value = payload
                existing.expires_at = expires_at
            else:
                db.add(CacheEntry(key=k, value=payload, expires_at=expires_at))
            db.commit()
        finally:
            db.close()
    except Exception:
        pass
