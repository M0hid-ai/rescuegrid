// RescueGrid by InitialCommitSiri — lazy Firebase init (Firestore listeners, Anonymous Auth, FCM).
import type { FirebaseApp } from "firebase/app";
import { FIREBASE_CONFIG, FIREBASE_ENABLED } from "./config";

let appPromise: Promise<FirebaseApp | null> | null = null;

export function getFirebaseApp(): Promise<FirebaseApp | null> {
  if (!FIREBASE_ENABLED) return Promise.resolve(null);
  if (!appPromise) {
    appPromise = (async () => {
      const { initializeApp, getApps } = await import("firebase/app");
      const app = getApps()[0] ?? initializeApp(FIREBASE_CONFIG);
      try {
        const { getAuth, signInAnonymously } = await import("firebase/auth");
        await signInAnonymously(getAuth(app));
      } catch {
        // Anonymous auth not enabled: reads still work with the demo rules.
      }
      return app;
    })();
  }
  return appPromise;
}
