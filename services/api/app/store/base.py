"""Store interface shared by the in-memory and Firestore backends.

RescueGrid by InitialCommitSiri. Documents are plain JSON-mode dicts that
validate against shared/schemas. Collections: incidents, teams, assignments,
sitreps, meta/plan.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class Store(ABC):
    kind: str = "base"

    @abstractmethod
    def list(self, collection: str) -> list[dict]: ...

    @abstractmethod
    def get(self, collection: str, doc_id: str) -> dict | None: ...

    @abstractmethod
    def put(self, collection: str, doc_id: str, data: dict) -> None: ...

    @abstractmethod
    def delete(self, collection: str, doc_id: str) -> None: ...

    def put_many(self, collection: str, docs: list[dict], key: str = "id") -> None:
        for d in docs:
            self.put(collection, d[key], d)

    def replace_collection(self, collection: str, docs: list[dict], key: str = "id") -> None:
        keep = {d[key] for d in docs}
        for existing in self.list(collection):
            if existing.get(key) not in keep:
                self.delete(collection, existing[key])
        self.put_many(collection, docs, key)

    def get_plan(self) -> dict | None:
        return self.get("meta", "plan")

    def set_plan(self, plan: dict) -> None:
        self.put("meta", "plan", plan)

    def clear(self) -> None:
        for c in ("incidents", "teams", "assignments", "sitreps"):
            for d in self.list(c):
                self.delete(c, d["id"])
        self.delete("meta", "plan")

    def snapshot(self) -> dict:
        sitreps = sorted(self.list("sitreps"), key=lambda s: s.get("created_at", ""))
        return {
            "incidents": self.list("incidents"),
            "teams": self.list("teams"),
            "assignments": self.list("assignments"),
            "sitrep": sitreps[-1] if sitreps else None,
            "plan": self.get_plan(),
            "store": self.kind,
        }
