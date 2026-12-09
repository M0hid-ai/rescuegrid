"use client";
// RescueGrid by InitialCommitSiri — Google Maps JavaScript API view (@vis.gl/react-google-maps).
import { useEffect } from "react";
import { AdvancedMarker, APIProvider, Map, useMap } from "@vis.gl/react-google-maps";
import { DEFAULT_CENTER, DEFAULT_ZOOM, GOOGLE_MAPS_API_KEY, GOOGLE_MAPS_MAP_ID } from "@/lib/config";
import { buildingsColor, priorityColor, teamColor } from "@/lib/format";
import { maxBuildings, routeSegments, type MapViewProps } from "./types";

function DataLayers({ extent, buildings, showBuildings }: Pick<MapViewProps, "extent" | "buildings" | "showBuildings">) {
  const map = useMap();
  useEffect(() => {
    if (!map) return;
    const layer = new google.maps.Data({ map });
    const maxB = maxBuildings(buildings);
    if (buildings && showBuildings !== false) layer.addGeoJson({ ...buildings, features: buildings.features.map((f) => ({ ...f, properties: { ...f.properties, _kind: "b" } })) });
    if (extent) layer.addGeoJson(extent);
    layer.setStyle((f) => {
      if (f.getProperty("_kind") === "b") {
        return { strokeWeight: 0, fillColor: buildingsColor(Number(f.getProperty("buildings") ?? 0), maxB), fillOpacity: 0.55, clickable: false, zIndex: 1 };
      }
      return { strokeColor: "#1c64f2", strokeWeight: 1.5, fillColor: "#1c64f2", fillOpacity: 0.28, clickable: false, zIndex: 0 };
    });
    return () => layer.setMap(null);
  }, [map, extent, buildings, showBuildings]);
  return null;
}

function Recenter({ center, zoom }: { center?: { lat: number; lng: number }; zoom?: number }) {
  const map = useMap();
  const lat = center?.lat;
  const lng = center?.lng;
  useEffect(() => {
    if (!map || lat == null || lng == null) return;
    map.panTo({ lat, lng });
    if (zoom) map.setZoom(zoom);
  }, [map, lat, lng, zoom]);
  return null;
}

function Routes({ assignments, teams }: Pick<MapViewProps, "assignments" | "teams">) {
  const map = useMap();
  useEffect(() => {
    if (!map) return;
    const lines = routeSegments(assignments).map((s) => {
      const color = teamColor(teams?.find((t) => t.id === s.teamId)?.type ?? "");
      const dashed = s.mode === "boat";
      return new google.maps.Polyline({
        map,
        path: [
          { lat: s.from[0], lng: s.from[1] },
          { lat: s.to[0], lng: s.to[1] },
        ],
        strokeColor: color,
        strokeOpacity: dashed ? 0 : 0.9,
        strokeWeight: 3.5,
        icons: dashed ? [{ icon: { path: "M 0,-1 0,1", strokeOpacity: 1, strokeColor: color, scale: 3 }, offset: "0", repeat: "14px" }] : undefined,
      });
    });
    return () => lines.forEach((l) => l.setMap(null));
  }, [map, assignments, teams]);
  return null;
}

export default function GoogleMapView(p: MapViewProps) {
  const center = p.center ?? DEFAULT_CENTER;
  return (
    <APIProvider apiKey={GOOGLE_MAPS_API_KEY}>
      <Map
        className={p.className ?? "h-full w-full"}
        defaultCenter={center}
        defaultZoom={p.zoom ?? DEFAULT_ZOOM}
        mapId={GOOGLE_MAPS_MAP_ID || "DEMO_MAP_ID"}
        gestureHandling="greedy"
        mapTypeControl
        streetViewControl={false}
        onClick={(e) => {
          const ll = e.detail.latLng;
          if (ll && p.onPick) p.onPick(ll.lat, ll.lng);
        }}
      >
        <DataLayers extent={p.extent} buildings={p.buildings} showBuildings={p.showBuildings} />
        <Routes assignments={p.assignments} teams={p.teams} />
        {p.center && <Recenter center={p.center} zoom={p.zoom} />}
        {p.incidents?.map((inc) => (
          <AdvancedMarker key={inc.id} position={{ lat: inc.location.lat, lng: inc.location.lng }} onClick={() => p.onSelect?.(inc.id)} title={inc.triage?.summary_en ?? inc.id}>
            <span
              className="flex items-center justify-center rounded-full border-2 border-white text-[11px] font-semibold text-white shadow"
              style={{
                width: inc.id === p.selectedId ? 26 : 22,
                height: inc.id === p.selectedId ? 26 : 22,
                background: inc.status === "resolved" ? "#9ca3af" : priorityColor(inc.priority?.score),
              }}
            >
              {inc.priority?.rank ?? "·"}
            </span>
          </AdvancedMarker>
        ))}
        {p.teams?.map((t) => (
          <AdvancedMarker key={t.id} position={t.location} title={t.name}>
            <span className="rounded border-2 bg-white px-1 text-[11px] font-semibold shadow" style={{ borderColor: teamColor(t.type), color: teamColor(t.type) }}>
              {t.name.split(" ")[0]}
            </span>
          </AdvancedMarker>
        ))}
        {p.pin && (
          <AdvancedMarker position={p.pin}>
            <span className="block h-5 w-5 rounded-full border-[3px] border-white bg-signal shadow" />
          </AdvancedMarker>
        )}
      </Map>
    </APIProvider>
  );
}
