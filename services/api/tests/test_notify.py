"""FCM push: absolute HTTPS click-through link, only for teams with tokens (firebase_admin mocked)."""

import sys
import types

from app.notify import notify_teams
from app.store.memory import MemoryStore


class FakeStore(MemoryStore):
    kind = "firestore"


def _fake_messaging(sent):
    m = types.ModuleType("firebase_admin.messaging")

    class Obj:
        def __init__(self, *a, **k):
            self.__dict__.update(k)

    m.Message = m.Notification = m.WebpushConfig = m.WebpushFCMOptions = Obj
    m.send = lambda msg: sent.append(msg)
    return m


def test_push_uses_absolute_link(monkeypatch):
    sent = []
    pkg = types.ModuleType("firebase_admin")
    pkg.messaging = _fake_messaging(sent)
    monkeypatch.setitem(sys.modules, "firebase_admin", pkg)
    monkeypatch.setitem(sys.modules, "firebase_admin.messaging", pkg.messaging)
    monkeypatch.setenv("WEB_ORIGIN", "https://demo.web.app/")

    s = FakeStore()
    s.put("teams", "boat-1", {"id": "boat-1", "name": "Boat-1", "fcm_token": "tok-123456789"})
    s.put("teams", "med-1", {"id": "med-1", "name": "Med-1", "fcm_token": None})
    s.put("assignments", "boat-1", {"stops": [{"incident_id": "i1"}]})
    out = notify_teams(s, ["boat-1", "med-1"], 7)
    assert out == {"sent": 1, "skipped": 1}
    msg = sent[0]
    assert msg.token == "tok-123456789"
    assert msg.webpush.fcm_options.link == "https://demo.web.app/team/?id=boat-1"
    assert msg.data == {"team_id": "boat-1", "plan_version": "7"}


def test_push_skipped_without_firestore():
    out = notify_teams(MemoryStore(), ["boat-1"], 1)
    assert out["sent"] == 0
