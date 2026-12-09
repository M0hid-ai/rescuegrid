// RescueGrid by InitialCommitSiri — typed client for the FastAPI backend.
import { API_URL } from "./config";
import type { Assignment, HazardConfig, Incident, PlanMeta, Sitrep, Team } from "@/types/contracts";

export type LiveState = {
  incidents: Incident[];
  teams: Team[];
  assignments: Assignment[];
  sitrep: Sitrep | null;
  plan: PlanMeta | null;
  store?: string;
};

export type IngestResult = {
  incident: Incident;
  plan: (PlanMeta & { changed_teams?: string[]; matrix_source?: string }) | null;
  triage_source: string | null;
  rationale_source: string | null;
  agent_trace: string[];
};

export type Health = {
  ok: boolean;
  hazard: string;
  store: string;
  gemini: { configured: boolean; available: boolean; model: string; live_model: string; last_error: string | null };
  demo_cache: boolean;
  routes_api: boolean;
  satellite_layer: string;
};

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, init);
  } catch {
    throw new ApiError(0, `Cannot reach the RescueGrid API at ${API_URL}`);
  }
  if (!res.ok) {
    let msg = res.statusText;
    try {
      const body = await res.json();
      msg = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail ?? body);
    } catch {
      /* not json */
    }
    throw new ApiError(res.status, msg);
  }
  return res.json() as Promise<T>;
}

const json = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body ?? {}),
});

export const api = {
  health: () => req<Health>("/health"),
  state: () => req<LiveState>("/state"),
  hazards: () => req<HazardConfig[]>("/hazards"),
  geo: (hazard: string, layer: "extent" | "buildings") => req<GeoJSON.FeatureCollection>(`/geo/${hazard}/${layer}`),
  report: (form: FormData) => req<IngestResult>("/report", { method: "POST", body: form }),
  voiceNote: (form: FormData) => req<IngestResult>("/voice/note", { method: "POST", body: form }),
  voiceIncident: (body: Record<string, unknown>) => req<IngestResult>("/voice/incident", json(body)),
  voiceToken: () => req<{ mode: "ephemeral" | "unavailable"; token?: string; model: string; reason?: string }>("/voice/token", { method: "POST" }),
  dispatch: () => req<{ plan: PlanMeta; assignments: Assignment[] }>("/dispatch", json({})),
  teamStatus: (id: string, status: Team["status"], incident_id?: string) =>
    req<{ team: Team; plan: PlanMeta }>(`/teams/${encodeURIComponent(id)}/status`, json({ status, incident_id })),
  fcmToken: (id: string, token: string) => req<{ ok: boolean }>(`/teams/${encodeURIComponent(id)}/fcm-token`, json({ token })),
  sitrep: () => req<{ sitrep: Sitrep; source: string }>("/sitrep", { method: "POST" }),
  seed: () => req<{ hazard: string; scenario?: { title_en: string; title_ur: string; center: { lat: number; lng: number }; zoom: number } }>("/demo/seed"),
  reset: (with_incidents = true) => req<{ ok: boolean }>("/demo/reset", json({ with_incidents })),
};
