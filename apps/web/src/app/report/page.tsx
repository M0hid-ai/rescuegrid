"use client";
// RescueGrid by InitialCommitSiri — /report: photo / text / voice emergency report for the public.
import { useEffect, useRef, useState } from "react";
import { Header } from "@/components/Header";
import { MapView } from "@/components/map/MapView";
import { VoiceIntake } from "@/components/report/VoiceIntake";
import { api, type IngestResult } from "@/lib/api";
import { DEFAULT_CENTER } from "@/lib/config";
import { useLang } from "@/lib/i18n";
import { PoweredBy } from "@/lib/powered";

type Loc = { lat: number; lng: number; source: "gps" | "manual" } | null;

// Quick pins inside the demo AOI so a presenter far from Punjab can still report "in" the flood.
const DEMO_PINS = [
  { label: "Flooded village, Sutlej bank", lat: 30.96, lng: 74.46 },
  { label: "School near the river", lat: 30.926, lng: 74.386 },
  { label: "Roadside camp", lat: 31.09, lng: 74.39 },
];

function Confirmation({ r, onAgain }: { r: IngestResult; onAgain: () => void }) {
  const { t, lang } = useLang();
  const inc = r.incident;
  return (
    <div className="mx-auto max-w-lg px-4 py-8">
      <div className="rounded border-2 border-[#2b8a3e] bg-paper p-5">
        <h1 className="text-xl font-semibold text-[#2b8a3e]">{lang === "ur" ? <span className="urdu">{t("received")}</span> : t("received")}</h1>
        <p className={`mt-2 text-ink-2 ${lang === "ur" ? "urdu" : ""}`}>{t("receivedBody")}</p>
        <div className="mt-4 space-y-1 border-t border-line pt-3 text-sm">
          <p>{inc.triage?.summary_en}</p>
          <p className="urdu text-ink-2">{inc.triage?.summary_ur}</p>
          <p className="text-xs text-muted">
            Reference {inc.id} · priority #{inc.priority?.rank} ({inc.priority?.score?.toFixed(2)}) ·{" "}
            {inc.verification?.satellite_confirmed ? "inside the satellite hazard map" : "outside the satellite hazard map"} ·{" "}
            {inc.assigned_team ? `team ${inc.assigned_team} assigned` : "awaiting a team"}
          </p>
          <p className="font-mono text-[10px] text-muted">
            agents: {r.agent_trace.join(" → ")} · triage: {r.triage_source}
          </p>
        </div>
      </div>
      <button onClick={onAgain} className="mt-4 w-full rounded border border-line bg-paper py-3 text-sm font-medium">
        {t("anotherReport")}
      </button>
    </div>
  );
}

export default function ReportPage() {
  const { t, lang, setLang } = useLang();
  const [loc, setLoc] = useState<Loc>(null);
  const [gpsState, setGpsState] = useState<"pending" | "ok" | "denied">("pending");
  const [photo, setPhoto] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [result, setResult] = useState<IngestResult | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!("geolocation" in navigator)) {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setGpsState("denied");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (p) => {
        setLoc({ lat: p.coords.latitude, lng: p.coords.longitude, source: "gps" });
        setGpsState("ok");
      },
      () => setGpsState("denied"),
      { enableHighAccuracy: true, timeout: 10000 },
    );
  }, []);

  useEffect(() => {
    if (!photo) return;
    const url = URL.createObjectURL(photo);
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [photo]);

  const submit = async () => {
    setErr(null);
    if (!photo && !text.trim()) return setErr(lang === "ur" ? "تصویر یا تفصیل بھیجیں" : "Add a photo or a short description.");
    setBusy(true);
    try {
      const form = new FormData();
      if (photo) form.append("photo", photo);
      if (text.trim()) form.append("text", text.trim());
      if (loc) {
        form.append("lat", String(loc.lat));
        form.append("lng", String(loc.lng));
        form.append("location_source", loc.source);
      }
      setResult(await api.report(form));
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const reset = () => {
    setResult(null);
    setPhoto(null);
    setPreview(null);
    setText("");
  };

  if (result) {
    return (
      <div className="flex min-h-dvh flex-col">
        <Header />
        <Confirmation r={result} onAgain={reset} />
      </div>
    );
  }

  return (
    <div className="flex min-h-dvh flex-col">
      <Header />
      <main className="mx-auto w-full max-w-lg flex-1 px-4 py-5" dir={lang === "ur" ? "rtl" : "ltr"}>
        <div className="flex items-center justify-between gap-2">
          <h1 className={`text-xl font-semibold ${lang === "ur" ? "urdu" : ""}`}>{lang === "ur" ? "ہنگامی اطلاع" : "Report an emergency"}</h1>
          <div className="flex overflow-hidden rounded border border-line text-sm" dir="ltr">
            <button onClick={() => setLang("en")} className={`px-3 py-1 ${lang === "en" ? "bg-ink text-white" : "bg-paper"}`}>English</button>
            <button onClick={() => setLang("ur")} className={`px-3 py-1 ${lang === "ur" ? "bg-ink text-white" : "bg-paper"}`}>اردو</button>
          </div>
        </div>

        <VoiceIntake loc={loc} onDone={setResult} />

        <div className="my-5 flex items-center gap-3 text-xs text-muted">
          <span className="h-px flex-1 bg-line" /> {lang === "ur" ? "یا تصویر بھیجیں" : "or send a photo"} <span className="h-px flex-1 bg-line" />
        </div>

        <section className="rounded border border-line bg-paper p-4">
          <PoweredBy tools={["Gemini multimodal (structured output)", "ADK IntakeAgent"]} className="mb-2" />
          <input
            ref={fileRef}
            type="file"
            accept="image/*"
            capture="environment"
            className="hidden"
            onChange={(e) => setPhoto(e.target.files?.[0] ?? null)}
          />
          <button onClick={() => fileRef.current?.click()} className="flex w-full items-center justify-center rounded border-2 border-dashed border-line bg-canvas py-6 text-sm font-medium text-ink-2">
            {preview ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={preview} alt="Selected" className="max-h-48 rounded object-contain" />
            ) : (
              <span className={lang === "ur" ? "urdu" : ""}>{t("takePhoto")}</span>
            )}
          </button>
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={3}
            placeholder={t("describe")}
            className={`mt-3 w-full rounded border border-line p-2 text-sm ${lang === "ur" ? "urdu" : ""}`}
          />
        </section>

        <section className="mt-4 rounded border border-line bg-paper p-4">
          <div className="flex items-center justify-between text-sm">
            <span className="font-medium">{t("location")}</span>
            <span className="text-xs text-muted" dir="ltr">
              {loc ? `${loc.lat.toFixed(4)}, ${loc.lng.toFixed(4)} (${loc.source})` : photo ? "will use photo GPS (EXIF) if present" : "—"}
            </span>
          </div>
          <p className={`mt-1 text-xs ${gpsState === "denied" ? "text-[#a46b00]" : "text-muted"} ${lang === "ur" ? "urdu" : ""}`}>
            {gpsState === "pending" ? t("locating") : gpsState === "ok" ? t("locationFound") : t("locationDenied")}
          </p>
          <div className="mt-2 h-52 overflow-hidden rounded border border-line" dir="ltr">
            <MapView
              center={loc?.source === "gps" ? loc : DEFAULT_CENTER}
              zoom={loc?.source === "gps" ? 13 : 11}
              pin={loc}
              onPick={(lat, lng) => setLoc({ lat, lng, source: "manual" })}
              showBuildings={false}
            />
          </div>
          <div className="mt-2 flex flex-wrap gap-1.5" dir="ltr">
            <span className="text-[11px] text-muted">Demo pins:</span>
            {DEMO_PINS.map((p) => (
              <button key={p.label} onClick={() => setLoc({ lat: p.lat, lng: p.lng, source: "manual" })} className="rounded border border-line px-2 py-0.5 text-[11px] hover:bg-canvas">
                {p.label}
              </button>
            ))}
          </div>
        </section>

        {err && <p className="mt-3 rounded bg-[#fff5f5] px-3 py-2 text-sm text-p1">{err}</p>}
        <button onClick={submit} disabled={busy} className="mt-4 w-full rounded bg-signal py-4 text-base font-semibold text-white shadow disabled:opacity-60">
          {busy ? t("sending") : t("send")}
        </button>
        <p className="mt-3 text-center text-[11px] text-muted">RescueGrid by InitialCommitSiri · location comes only from GPS, photo EXIF or your pin — never guessed from the image.</p>
      </main>
    </div>
  );
}
