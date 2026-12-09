"use client";
// RescueGrid by InitialCommitSiri — voice intake. Records a voice note and sends it to Gemini as audio.
import { useRef, useState } from "react";
import { api, type IngestResult } from "@/lib/api";
import { useLang } from "@/lib/i18n";
import { PoweredBy } from "@/lib/powered";

type Props = { loc: { lat: number; lng: number; source: "gps" | "manual" } | null; onDone: (r: IngestResult) => void };

export function VoiceIntake({ loc, onDone }: Props) {
  const { t, lang } = useLang();
  const [recording, setRecording] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const recRef = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);

  const start = async () => {
    setErr(null);
    if (!loc) return setErr(lang === "ur" ? "پہلے مقام منتخب کریں" : "Set your location first (GPS or tap the map).");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const rec = new MediaRecorder(stream);
      chunks.current = [];
      rec.ondataavailable = (e) => e.data.size && chunks.current.push(e.data);
      rec.onstop = async () => {
        stream.getTracks().forEach((tr) => tr.stop());
        const blob = new Blob(chunks.current, { type: rec.mimeType || "audio/webm" });
        setBusy(true);
        try {
          const form = new FormData();
          form.append("audio", blob, "voice-note.webm");
          form.append("lat", String(loc.lat));
          form.append("lng", String(loc.lng));
          form.append("location_source", loc.source);
          onDone(await api.voiceNote(form));
        } catch (e) {
          setErr((e as Error).message);
        } finally {
          setBusy(false);
        }
      };
      rec.start();
      recRef.current = rec;
      setRecording(true);
    } catch (e) {
      setErr(`Microphone unavailable: ${(e as Error).message}`);
    }
  };

  const stop = () => {
    recRef.current?.stop();
    setRecording(false);
  };

  return (
    <section className="mt-4 rounded border border-line bg-paper p-4 text-center">
      <PoweredBy tools={["Gemini audio understanding", "ADK IntakeAgent"]} className="mb-2 justify-center" />
      <button
        onClick={recording ? stop : start}
        disabled={busy}
        aria-label={recording ? t("stop") : t("speak")}
        className={`mx-auto flex h-28 w-28 items-center justify-center rounded-full text-white shadow-lg transition-transform active:scale-95 disabled:opacity-60 ${recording ? "bg-p1" : "bg-ink"}`}
      >
        <svg viewBox="0 0 24 24" className="h-12 w-12" fill="currentColor" aria-hidden>
          {recording ? <rect x="6" y="6" width="12" height="12" rx="2" /> : <path d="M12 14a3 3 0 0 0 3-3V5a3 3 0 0 0-6 0v6a3 3 0 0 0 3 3Zm5-3a5 5 0 0 1-10 0H5a7 7 0 0 0 6 6.92V21h2v-3.08A7 7 0 0 0 19 11h-2Z" />}
        </svg>
      </button>
      <p className={`mt-2 text-sm font-medium ${lang === "ur" ? "urdu" : ""}`}>{busy ? t("sending") : recording ? t("stop") : t("speak")}</p>
      <p className="text-[11px] text-muted">Voice note · Urdu or English</p>
      {err && <p className="mt-2 text-xs text-p1">{err}</p>}
    </section>
  );
}
