import type { Assignment, Incident, Team } from "@/types/contracts";

export type MapViewProps = {
  extent?: GeoJSON.FeatureCollection | null;
  buildings?: GeoJSON.FeatureCollection | null;
  incidents?: Incident[];
  teams?: Team[];
  assignments?: Assignment[];
  selectedId?: string | null;
  onSelect?: (incidentId: string) => void;
  /** Report page: tap to drop a manual pin */
  onPick?: (lat: number, lng: number) => void;
  pin?: { lat: number; lng: number } | null;
  center?: { lat: number; lng: number };
  zoom?: number;
  showBuildings?: boolean;
  className?: string;
};

export type Segment = { from: [number, number]; to: [number, number]; mode: "road" | "boat"; teamId: string };

/** Split each assignment path into legs with their travel mode. */
export function routeSegments(assignments: Assignment[] = []): Segment[] {
  const out: Segment[] = [];
  for (const a of assignments) {
    const pts = a.path ?? [];
    for (let i = 1; i < pts.length; i++) {
      out.push({
        from: [pts[i - 1].lat, pts[i - 1].lng],
        to: [pts[i].lat, pts[i].lng],
        mode: pts[i].mode === "boat" ? "boat" : "road",
        teamId: a.team_id,
      });
    }
  }
  return out;
}

export function maxBuildings(fc?: GeoJSON.FeatureCollection | null): number {
  let m = 0;
  for (const f of fc?.features ?? []) m = Math.max(m, Number((f.properties as { buildings?: number } | null)?.buildings ?? 0));
  return m;
}
