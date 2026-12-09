"use client";
// RescueGrid by InitialCommitSiri — voice intake.
// Primary: Gemini Live conversation (ephemeral token). Fallback: record a voice note that
// the IntakeAgent reads as audio and turns into the same structured triage.
import { useEffect, useRef, useState } from "react";
import { api, type IngestResult } from "@/lib/api";
import { useLang } from "@/lib/i18n";
import { PoweredBy } from "@/lib/powered";
import { useLiveVoice } from "./LiveVoice";

type Loc = { lat: number; lng: number; source: "gps" | "manual" };
type Props = { loc: Loc | null; onDone: (r: IngestResult) => void };

export function VoiceIntake({ loc, onDone }: Props) {
  const { t, lang } = useLang();
  const [mode, setMode] = useState<"live" | "note">("note");
  const [recording, setRecording] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const recRef = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);
  const live = useLiveVoice(onDone);

  useEffect(() => {
    api
      .health()
      .then((h) => setMode(h.gemini.available ? "live" : "note"))
      .catch(() => setMode("note"));
  }, []);

  useEffect(() => {
    if (live.status === "error" && mode === "live") {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setMode("note");
      setNotice(lang === "ur" ? "لائیو آواز دستیاب نہیں — وائس نوٹ ریکارڈ کریں" : "Live voice unavailable, so record a voice note instead.");
    }
  }, [live.status, mode, lang]);

  const needLoc = () => {
    setErr(lang === "ur" ? "پہلے مقام منتخب کریں" : "Set your location first (GPS or tap the map).");
  };

  const startNote = async () => {
    if (!loc) return needLoc();
    setErr(null);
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

  const stopNote = () => {
    recRef.current?.stop();
    setRecording(false);
  };

  const liveActive = live.status === "connecting" || live.status === "live" || live.status === "creating";
  const active = mode === "live" ? liveActive : recording;

  const onMic = () => {
    if (mode === "live") {
      if (liveActive) return void live.stop();
      if (!loc) return needLoc();
      setErr(null);
      return void live.start(loc);
    }
    return recording ? stopNote() : void startNote();
  };

  const label =
    mode === "live"
      ? live.status === "connecting"
        ? "Connecting…"
        : live.status === "live"
          ? lang === "ur" ? "بات کریں… (روکنے کے لیے دبائیں)" : "Listening… tap to end"
          : live.status === "creating" || live.status === "done"
            ? lang === "ur" ? "اطلاع درج ہو رہی ہے…" : "Creating your report…"
            : t("speak")
      : busy
        ? t("sending")
        : recording
          ? t("stop")
          : t("speak");

  return (
    <section className="mt-4 rounded border border-line bg-paper p-4 text-center">
      <PoweredBy
        tools={mode === "live" ? ["Gemini Live API (ephemeral token)", "ADK CommandAgent"] : ["Gemini audio understanding", "ADK IntakeAgent"]}
        className="mb-2 justify-center"
      />
      <button
        onClick={onMic}
        disabled={busy || live.status === "creating" || live.status === "done"}
        aria-label={label}
        className={`mx-auto flex h-28 w-28 items-center justify-center rounded-full text-white shadow-lg transition-transform active:scale-95 disabled:opacity-60 ${active ? "bg-p1" : "bg-ink"}`}
      >
        <svg viewBox="0 0 24 24" className="h-12 w-12" fill="currentColor" aria-hidden>
          {active ? <rect x="6" y="6" width="12" height="12" rx="2" /> : <path d="M12 14a3 3 0 0 0 3-3V5a3 3 0 0 0-6 0v6a3 3 0 0 0 3 3Zm5-3a5 5 0 0 1-10 0H5a7 7 0 0 0 6 6.92V21h2v-3.08A7 7 0 0 0 19 11h-2Z" />}
        </svg>
      </button>
      <p className={`mt-2 text-sm font-medium ${lang === "ur" ? "urdu" : ""}`}>{label}</p>
      <p className="text-[11px] text-muted" dir="ltr">
        {mode === "live" ? "Live conversation · Urdu or English" : "Voice note · Urdu or English"}
        {" · "}
        <button className="underline" onClick={() => setMode(mode === "live" ? "note" : "live")} disabled={active}>
          {mode === "live" ? "use voice note" : "try live"}
        </button>
      </p>

      {mode === "live" && live.lines.length > 0 && (
        <div className="mt-3 max-h-48 space-y-1 overflow-y-auto rounded bg-canvas p-2 text-left text-[13px]" dir="auto" aria-live="polite">
          {live.lines.map((l, i) => (
            <p key={i} className={l.who === "agent" ? "text-ink" : "text-water"}>
              <span className="mr-1 text-[10px] font-semibold uppercase text-muted">{l.who === "agent" ? "RescueGrid" : lang === "ur" ? "آپ" : "You"}</span>
              {l.text}
            </p>
          ))}
        </div>
      )}
      {notice && <p className="mt-2 text-xs text-[#a46b00]">{notice}</p>}
      {(err || live.error) && <p className="mt-2 text-xs text-p1">{err ?? live.error}</p>}
    </section>
  );
}
