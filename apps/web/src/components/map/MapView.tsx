"use client";
// Chooses Google Maps (when NEXT_PUBLIC_GOOGLE_MAPS_API_KEY is set) or the Leaflet fallback.
import dynamic from "next/dynamic";
import { MAP_PROVIDER } from "@/lib/config";
import type { MapViewProps } from "./types";

const Loading = () => <div className="flex h-full w-full items-center justify-center bg-[#dfe7ef] text-sm text-muted">Loading map…</div>;

const GoogleMapView = dynamic(() => import("./GoogleMapView"), { ssr: false, loading: Loading });
const LeafletMapView = dynamic(() => import("./LeafletMapView"), { ssr: false, loading: Loading });

export function MapView(props: MapViewProps) {
  return MAP_PROVIDER === "google" ? <GoogleMapView {...props} /> : <LeafletMapView {...props} />;
}

export const mapProviderName = MAP_PROVIDER === "google" ? "Google Maps JavaScript API" : "Leaflet + OpenStreetMap (fallback)";
