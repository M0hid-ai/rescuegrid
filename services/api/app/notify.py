"""Firebase Cloud Messaging push for team assignments (best effort; the team page also listens to Firestore)."""

from __future__ import annotations

import logging

from app.store.base import Store

log = logging.getLogger(__name__)


def notify_teams(store: Store, team_ids: list[str], plan_version: int) -> dict:
    if store.kind != "firestore" or not team_ids:
        return {"sent": 0, "skipped": len(team_ids), "reason": "fcm requires Firestore/Firebase mode"}
    try:
        from firebase_admin import messaging
    except Exception:
        return {"sent": 0, "skipped": len(team_ids), "reason": "firebase_admin unavailable"}
    sent = 0
    for tid in team_ids:
        team = store.get("teams", tid) or {}
        token = team.get("fcm_token")
        if not token:
            continue
        a = store.get("assignments", tid) or {}
        n = len(a.get("stops", []))
        try:
            messaging.send(
                messaging.Message(
                    token=token,
                    notification=messaging.Notification(
                        title=f"RescueGrid: plan v{plan_version}",
                        body=f"{team.get('name', tid)}: {n} stop(s) assigned. Open your team page.",
                    ),
                    data={"team_id": tid, "plan_version": str(plan_version)},
                    webpush=messaging.WebpushConfig(fcm_options=messaging.WebpushFCMOptions(link=f"/team/?id={tid}")),
                )
            )
            sent += 1
        except Exception as exc:
            log.warning("FCM send failed for %s: %s", tid, type(exc).__name__)
    return {"sent": sent, "skipped": len(team_ids) - sent}
