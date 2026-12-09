"""In-memory store (default; used when Firestore is not configured)."""

from __future__ import annotations

import copy
import threading

from app.store.base import Store


class MemoryStore(Store):
    kind = "memory"

    def __init__(self) -> None:
        self._data: dict[str, dict[str, dict]] = {}
        self._lock = threading.RLock()

    def list(self, collection: str) -> list[dict]:
        with self._lock:
            return [copy.deepcopy(v) for v in self._data.get(collection, {}).values()]

    def get(self, collection: str, doc_id: str) -> dict | None:
        with self._lock:
            v = self._data.get(collection, {}).get(doc_id)
            return copy.deepcopy(v) if v is not None else None

    def put(self, collection: str, doc_id: str, data: dict) -> None:
        with self._lock:
            self._data.setdefault(collection, {})[doc_id] = copy.deepcopy(data)

    def delete(self, collection: str, doc_id: str) -> None:
        with self._lock:
            self._data.get(collection, {}).pop(doc_id, None)
