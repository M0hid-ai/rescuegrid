// RescueGrid by InitialCommitSiri — display helpers.
import type { Incident } from "@/types/contracts";

export function priorityColor(score?: number | null): string {
  if (score == null) return "#6b7280";
  if (score >= 0.7) return "#c92a2a";
  if (score >= 0.5) return "#e8590c";
  if (score >= 0.3) return "#f08c00";
  return "#2b8a3e";
}

export function priorityLabel(score?: number | null): string {
  if (score == null) return "–";
  if (score >= 0.7) return "Critical";
  if (score >= 0.5) return "High";
  if (score >= 0.3) return "Medium";
  return "Low";
}

// Sequential ramp for buildings-at-risk grid (light -> dark orange)
const RAMP = ["#fff4e6", "#ffd8a8", "#ffa94d", "#fd7e14", "#d9480f"];
export function buildingsColor(count: number, max: number): string {
  if (max <= 0) return RAMP[0];
  const i = Math.min(RAMP.length - 1, Math.floor((count / max) * RAMP.length));
  return RAMP[i];
}

export const TEAM_COLORS: Record<string, string> = {
  boat: "#1c64f2",
  medical: "#c2255c",
  heavy_rescue: "#5f3dc4",
};
export const teamColor = (type: string) => TEAM_COLORS[type] ?? "#374151";

export function timeAgo(iso: string): string {
  const mins = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 60000));
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins} min ago`;
  const h = Math.floor(mins / 60);
  return `${h} h ${mins % 60} min ago`;
}

export const navUrl = (lat: number, lng: number) => `https://www.google.com/maps/dir/?api=1&destination=${lat},${lng}`;

export function hazardFieldsText(inc: Incident): string {
  const f = (inc.triage?.hazard_fields ?? {}) as Record<string, unknown>;
  return Object.entries(f)
    .map(([k, v]) => `${k.replace(/_/g, " ")}: ${typeof v === "boolean" ? (v ? "yes" : "no") : String(v).replace(/_/g, " ")}`)
    .join(" · ");
}
