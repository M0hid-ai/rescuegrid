"use client";
// RescueGrid by InitialCommitSiri — live data hook.
// Firestore listeners when Firebase is configured; otherwise polls GET /state (same shape).
import { useEffect, useRef, useState } from "react";
import { api, type LiveState } from "./api";
import { FIREBASE_ENABLED } from "./config";
import { getFirebaseApp } from "./firebase";
import type { Assignment, Incident, PlanMeta, Sitrep, Team } from "@/types/contracts";

const EMPTY: LiveState = { incidents: [], teams: [], assignments: [], sitrep: null, plan: null };

export type LiveSource = "firestore" | "polling";

function sortIncidents(list: Incident[]) {
  return [...list].sort((a, b) => (a.priority?.rank ?? 9999) - (b.priority?.rank ?? 9999) || a.created_at.localeCompare(b.created_at));
}

export function useLiveState(pollMs = 2000) {
  const [state, setState] = useState<LiveState>(EMPTY);
  const [source, setSource] = useState<LiveSource>(FIREBASE_ENABLED ? "firestore" : "polling");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const tick = useRef(0);

  const refresh = async () => {
    try {
      const s = await api.state();
      setState({ ...s, incidents: sortIncidents(s.incidents) });
      setError(null);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let cancelled = false;
    const unsubs: Array<() => void> = [];
    let timer: ReturnType<typeof setInterval> | null = null;

    const startPolling = () => {
      setSource("polling");
      void refresh();
      timer = setInterval(() => {
        tick.current += 1;
        void refresh();
      }, pollMs);
    };

    (async () => {
      const app = FIREBASE_ENABLED ? await getFirebaseApp() : null;
      if (cancelled) return;
      if (!app) return startPolling();
      try {
        const { getFirestore, collection, onSnapshot, doc } = await import("firebase/firestore");
        const db = getFirestore(app);
        const onErr = () => {
          unsubs.forEach((u) => u());
          if (!cancelled && !timer) startPolling();
        };
        unsubs.push(
          onSnapshot(collection(db, "incidents"), (snap) => {
            setState((s) => ({ ...s, incidents: sortIncidents(snap.docs.map((d) => d.data() as Incident)) }));
            setLoading(false);
          }, onErr),
          onSnapshot(collection(db, "teams"), (snap) => setState((s) => ({ ...s, teams: snap.docs.map((d) => d.data() as Team) })), onErr),
          onSnapshot(collection(db, "assignments"), (snap) => setState((s) => ({ ...s, assignments: snap.docs.map((d) => d.data() as Assignment) })), onErr),
          onSnapshot(collection(db, "sitreps"), (snap) => {
            const all = snap.docs.map((d) => d.data() as Sitrep).sort((a, b) => a.created_at.localeCompare(b.created_at));
            setState((s) => ({ ...s, sitrep: all[all.length - 1] ?? null }));
          }, onErr),
          onSnapshot(doc(db, "meta", "plan"), (snap) => setState((s) => ({ ...s, plan: (snap.data() as PlanMeta) ?? null })), onErr),
        );
        setSource("firestore");
      } catch {
        startPolling();
      }
    })();

    return () => {
      cancelled = true;
      unsubs.forEach((u) => u());
      if (timer) clearInterval(timer);
    };
     
  }, [pollMs]);

  return { state, source, error, loading, refresh };
}
