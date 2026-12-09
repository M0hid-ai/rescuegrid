"use client";
// RescueGrid by InitialCommitSiri — Firebase Cloud Messaging opt-in for a field team.
// Best effort: the team page also listens live, so the demo works if push is blocked.
import { useState } from "react";
import { api } from "@/lib/api";
import { FIREBASE_CONFIG, FIREBASE_ENABLED, FIREBASE_VAPID_KEY } from "@/lib/config";
import { getFirebaseApp } from "@/lib/firebase";

export function PushOptIn({ teamId }: { teamId: string }) {
  const [status, setStatus] = useState<string | null>(null);
  if (!FIREBASE_ENABLED || !FIREBASE_VAPID_KEY) return null;

  const enable = async () => {
    try {
      setStatus("Requesting permission…");
      const { isSupported, getMessaging, getToken, onMessage } = await import("firebase/messaging");
      if (!(await isSupported())) return setStatus("Push not supported on this browser; live updates still work.");
      const perm = await Notification.requestPermission();
      if (perm !== "granted") return setStatus("Notifications blocked; live updates still work.");
      const reg = await navigator.serviceWorker.register(`/firebase-messaging-sw.js?config=${encodeURIComponent(JSON.stringify(FIREBASE_CONFIG))}`);
      const app = await getFirebaseApp();
      if (!app) return setStatus("Firebase not configured.");
      const messaging = getMessaging(app);
      const token = await getToken(messaging, { vapidKey: FIREBASE_VAPID_KEY, serviceWorkerRegistration: reg });
      await api.fcmToken(teamId, token);
      onMessage(messaging, (p) => setStatus(p.notification?.body ?? "Plan updated"));
      setStatus("Push notifications on.");
    } catch (e) {
      setStatus(`Push unavailable (${(e as Error).message}); live updates still work.`);
    }
  };

  return (
    <div className="mt-2 flex items-center gap-2 text-xs">
      <button onClick={enable} className="rounded border border-line px-2 py-1 font-medium hover:bg-canvas">
        Enable push alerts
      </button>
      {status && <span className="text-muted">{status}</span>}
    </div>
  );
}
