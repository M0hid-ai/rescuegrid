"""Store factory: Firestore when configured, otherwise in-memory (same interface)."""

from __future__ import annotations

import logging
from functools import lru_cache

from app.config import get_settings
from app.store.base import Store
from app.store.memory import MemoryStore

log = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_store() -> Store:
    s = get_settings()
    if s.use_firestore:
        try:
            from app.store.firestore import FirestoreStore

            store = FirestoreStore(s.gcp_project_id)
            store.list("meta")  # fail fast on bad credentials
            return store
        except Exception as exc:
            log.warning("Firestore unavailable (%s); using in-memory store", type(exc).__name__)
    return MemoryStore()


__all__ = ["Store", "get_store"]
