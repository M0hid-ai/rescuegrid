"use client";
// RescueGrid by InitialCommitSiri — Leaflet fallback map (no Google Maps key). Same layers as the Google map.
import "leaflet/dist/leaflet.css";
import { useEffect } from "react";
import { CircleMarker, GeoJSON, MapContainer, Polyline, TileLayer, Tooltip, useMap, useMapEvents } from "react-leaflet";
import { DEFAULT_CENTER, DEFAULT_ZOOM } from "@/lib/config";
import { buildingsColor, priorityColor, teamColor } from "@/lib/format";
import { maxBuildings, routeSegments, type MapViewProps } from "./types";

function PickHandler({ onPick }: { onPick?: (lat: number, lng: number) => void }) {
  useMapEvents({
    click(e) {
      onPick?.(e.latlng.lat, e.latlng.lng);
    },
  });
  return null;
}

/** MapContainer's center is only read on mount; follow later changes (e.g. GPS fix). */
function Recenter({ lat, lng, zoom }: { lat: number; lng: number; zoom?: number }) {
  const map = useMap();
  useEffect(() => {
    map.setView([lat, lng], zoom ?? map.getZoom());
  }, [map, lat, lng, zoom]);
  return null;
}

export default function LeafletMapView(p: MapViewProps) {
  const center = p.center ?? DEFAULT_CENTER;
  const maxB = maxBuildings(p.buildings);
  const segs = routeSegments(p.assignments);
  return (
    <MapContainer center={[center.lat, center.lng]} zoom={p.zoom ?? DEFAULT_ZOOM} className={p.className ?? "h-full w-full"} zoomControl>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      {p.extent && (
        <GeoJSON
          key={`extent-${p.extent.features.length}`}
          data={p.extent}
          style={{ color: "#1c64f2", weight: 1.5, fillColor: "#1c64f2", fillOpacity: 0.28 }}
        />
      )}
      {p.buildings && p.showBuildings !== false && (
        <GeoJSON
          key={`b-${p.buildings.features.length}`}
          data={p.buildings}
          style={(f) => ({
            stroke: false,
            fillColor: buildingsColor(Number(f?.properties?.buildings ?? 0), maxB),
            fillOpacity: 0.55,
          })}
        />
      )}
      {segs.map((s, i) => (
        <Polyline
          key={`seg-${i}`}
          positions={[s.from, s.to]}
          pathOptions={{ color: teamColor(p.teams?.find((t) => t.id === s.teamId)?.type ?? ""), weight: 3.5, dashArray: s.mode === "boat" ? "8 8" : undefined, opacity: 0.9 }}
        />
      ))}
      {p.incidents?.map((inc) => (
        <CircleMarker
          key={inc.id}
          center={[inc.location.lat, inc.location.lng]}
          radius={inc.id === p.selectedId ? 11 : 8}
          pathOptions={{
            color: "#ffffff",
            weight: 2,
            fillColor: inc.status === "resolved" ? "#9ca3af" : priorityColor(inc.priority?.score),
            fillOpacity: 1,
          }}
          eventHandlers={{ click: () => p.onSelect?.(inc.id) }}
        >
          <Tooltip direction="top" offset={[0, -6]}>
            <b>#{inc.priority?.rank ?? "–"}</b> {inc.triage?.summary_en ?? inc.id}
          </Tooltip>
        </CircleMarker>
      ))}
      {p.teams?.map((t) => (
        <CircleMarker
          key={t.id}
          center={[t.location.lat, t.location.lng]}
          radius={9}
          pathOptions={{ color: teamColor(t.type), weight: 3, fillColor: "#ffffff", fillOpacity: 1 }}
        >
          <Tooltip permanent direction="right" offset={[8, 0]} className="!text-[11px]">
            {t.name.split(" ")[0]}
          </Tooltip>
        </CircleMarker>
      ))}
      {p.pin && (
        <CircleMarker center={[p.pin.lat, p.pin.lng]} radius={10} pathOptions={{ color: "#ffffff", weight: 3, fillColor: "#d9480f", fillOpacity: 1 }} />
      )}
      {p.onPick && <PickHandler onPick={p.onPick} />}
      {p.center && <Recenter lat={p.center.lat} lng={p.center.lng} zoom={p.zoom} />}
    </MapContainer>
  );
}
