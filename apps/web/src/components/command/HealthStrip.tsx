"use client";
import { useEffect, useState } from "react";
import { api, type Health } from "@/lib/api";
import { mapProviderName } from "@/components/map/MapView";

function Chip({ ok, label }: { ok: boolean; label: string }) {
  return (
    <span className={`inline-flex items-center gap-1 rounded-sm px-1.5 py-px ${ok ? "bg-[#ebfbee] text-[#2b8a3e]" : "bg-[#fff9db] text-[#a46b00]"}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${ok ? "bg-[#2b8a3e]" : "bg-[#f08c00]"}`} />
      {label}
    </span>
  );
}

export function HealthStrip({ liveSource }: { liveSource: string }) {
  const [h, setH] = useState<Health | null>(null);
  useEffect(() => {
    api.health().then(setH).catch(() => setH(null));
    const id = setInterval(() => api.health().then(setH).catch(() => setH(null)), 15000);
    return () => clearInterval(id);
  }, []);
  if (!h) return <div className="px-3 py-1 text-[11px] text-p1">API offline</div>;
  return (
    <div className="flex flex-wrap gap-1 px-3 py-1.5 text-[10px]">
      <Chip ok={h.gemini.available} label={h.gemini.available ? `Gemini ${h.gemini.model}` : "Gemini: mock/cache"} />
      <Chip ok={h.satellite_layer === "real"} label={`Satellite: ${h.satellite_layer}`} />
      <Chip ok={h.routes_api} label={h.routes_api ? "Routes API" : "Routes: haversine"} />
      <Chip ok={liveSource === "firestore"} label={liveSource === "firestore" ? "Firestore live" : "Polling API"} />
      <Chip ok={mapProviderName.startsWith("Google")} label={mapProviderName.startsWith("Google") ? "Google Maps" : "Leaflet map"} />
    </div>
  );
}
