"""Firestore store via firebase-admin. Browsers subscribe to the same collections."""

from __future__ import annotations

import logging

from app.store.base import Store

log = logging.getLogger(__name__)


class FirestoreStore(Store):
    kind = "firestore"

    def __init__(self, project_id: str | None) -> None:
        import firebase_admin
        from firebase_admin import credentials, firestore

        if not firebase_admin._apps:
            opts = {"projectId": project_id} if project_id else None
            # Uses GOOGLE_APPLICATION_CREDENTIALS locally, the runtime service account on Cloud Run.
            firebase_admin.initialize_app(credentials.ApplicationDefault(), opts)
        self._db = firestore.client()

    def list(self, collection: str) -> list[dict]:
        return [d.to_dict() for d in self._db.collection(collection).stream()]

    def get(self, collection: str, doc_id: str) -> dict | None:
        snap = self._db.collection(collection).document(doc_id).get()
        return snap.to_dict() if snap.exists else None

    def put(self, collection: str, doc_id: str, data: dict) -> None:
        self._db.collection(collection).document(doc_id).set(data)

    def delete(self, collection: str, doc_id: str) -> None:
        self._db.collection(collection).document(doc_id).delete()

    def put_many(self, collection: str, docs: list[dict], key: str = "id") -> None:
        batch = self._db.batch()
        for d in docs:
            batch.set(self._db.collection(collection).document(d[key]), d)
        batch.commit()
