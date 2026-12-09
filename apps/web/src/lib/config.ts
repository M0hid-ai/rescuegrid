// RescueGrid by InitialCommitSiri — public runtime config (NEXT_PUBLIC_* are inlined at build time).

export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8080").replace(/\/$/, "");

export const GOOGLE_MAPS_API_KEY = process.env.NEXT_PUBLIC_GOOGLE_MAPS_API_KEY || "";
export const GOOGLE_MAPS_MAP_ID = process.env.NEXT_PUBLIC_GOOGLE_MAPS_MAP_ID || "";

export const MAP_PROVIDER: "google" | "leaflet" =
  (process.env.NEXT_PUBLIC_MAP_PROVIDER === "google" || (!process.env.NEXT_PUBLIC_MAP_PROVIDER && GOOGLE_MAPS_API_KEY)) &&
  GOOGLE_MAPS_API_KEY
    ? "google"
    : "leaflet";

export const FIREBASE_CONFIG = {
  apiKey: process.env.NEXT_PUBLIC_FIREBASE_API_KEY || "",
  authDomain: process.env.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN || "",
  projectId: process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID || "",
  appId: process.env.NEXT_PUBLIC_FIREBASE_APP_ID || "",
  messagingSenderId: process.env.NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID || "",
};
export const FIREBASE_VAPID_KEY = process.env.NEXT_PUBLIC_FIREBASE_VAPID_KEY || "";
export const FIREBASE_ENABLED = Boolean(FIREBASE_CONFIG.apiKey && FIREBASE_CONFIG.projectId && FIREBASE_CONFIG.appId);

// Default map view: Kasur / Sutlej demo AOI.
export const DEFAULT_CENTER = { lat: 31.04, lng: 74.42 };
export const DEFAULT_ZOOM = 11;

export const mediaUrl = (path?: string | null) => (path ? (path.startsWith("http") ? path : `${API_URL}${path}`) : null);
