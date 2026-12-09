"use client";
// RescueGrid by InitialCommitSiri — Gemini Live voice intake.
// The browser connects straight to Gemini Live with a single-use ephemeral token minted by
// POST /voice/token (locked to our model, system instruction and the create_incident tool).
// When the model calls create_incident, we POST /voice/incident with the device location.
import { useEffect, useRef, useState } from "react";
import type { LiveServerMessage, Session } from "@google/genai";
import { api, type IngestResult } from "@/lib/api";
import { base64ToBytes, bytesToBase64, floatTo16kPcm, PcmPlayer } from "@/lib/audio";

type Loc = { lat: number; lng: number; source: "gps" | "manual" };
type Line = { who: "caller" | "agent"; text: string };
export type LiveStatus = "idle" | "connecting" | "live" | "creating" | "done" | "error";

export function useLiveVoice(onDone: (r: IngestResult) => void) {
  const [status, setStatus] = useState<LiveStatus>("idle");
  const [lines, setLines] = useState<Line[]>([]);
  const [error, setError] = useState<string | null>(null);
  const session = useRef<Session | null>(null);
  const player = useRef<PcmPlayer | null>(null);
  const micCtx = useRef<AudioContext | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const transcript = useRef<Line[]>([]);
  const locRef = useRef<Loc | null>(null);

  const append = (who: Line["who"], text: string) => {
    if (!text) return;
    const arr = transcript.current;
    const last = arr[arr.length - 1];
    if (last && last.who === who) last.text += text;
    else arr.push({ who, text });
    setLines(arr.map((l) => ({ ...l })));
  };

  const cleanup = async () => {
    try {
      session.current?.close();
    } catch {
      /* already closed */
    }
    session.current = null;
    stream.current?.getTracks().forEach((t) => t.stop());
    stream.current = null;
    await micCtx.current?.close().catch(() => {});
    micCtx.current = null;
    await player.current?.close().catch(() => {});
    player.current = null;
  };

  useEffect(() => () => void cleanup(), []);

  const handleMessage = async (msg: LiveServerMessage) => {
    const sc = msg.serverContent;
    if (sc?.interrupted) player.current?.interrupt();
    if (sc?.inputTranscription?.text) append("caller", sc.inputTranscription.text);
    if (sc?.outputTranscription?.text) append("agent", sc.outputTranscription.text);
    for (const part of sc?.modelTurn?.parts ?? []) {
      const data = part.inlineData?.data;
      if (data && part.inlineData?.mimeType?.startsWith("audio/")) player.current?.play(base64ToBytes(data));
    }
    for (const call of msg.toolCall?.functionCalls ?? []) {
      if (call.name !== "create_incident" || !locRef.current) continue;
      setStatus("creating");
      try {
        const loc = locRef.current;
        const args = (call.args ?? {}) as Record<string, unknown>;
        const result = await api.voiceIncident({
          ...args,
          lat: loc.lat,
          lng: loc.lng,
          location_source: loc.source,
          transcript: transcript.current.map((l) => `${l.who}: ${l.text.trim()}`).join("\n"),
        });
        session.current?.sendToolResponse({
          functionResponses: [
            {
              id: call.id,
              name: call.name,
              response: {
                result: "created",
                reference: result.incident.id,
                priority_rank: result.incident.priority?.rank,
                team_assigned: Boolean(result.incident.assigned_team),
              },
            },
          ],
        });
        setStatus("done");
        // let the agent finish its closing sentence, then hand over to the confirmation screen
        setTimeout(() => {
          void cleanup();
          onDone(result);
        }, 6000);
      } catch (e) {
        session.current?.sendToolResponse({ functionResponses: [{ id: call.id, name: call.name, response: { error: (e as Error).message } }] });
        setError((e as Error).message);
        setStatus("error");
      }
    }
  };

  const start = async (loc: Loc) => {
    setError(null);
    transcript.current = [];
    setLines([]);
    locRef.current = loc;
    setStatus("connecting");
    try {
      const tok = await api.voiceToken();
      if (tok.mode !== "ephemeral" || !tok.token) throw new Error(tok.reason ?? "Live voice unavailable");
      const { GoogleGenAI, Modality } = await import("@google/genai");
      const ai = new GoogleGenAI({ apiKey: tok.token, httpOptions: { apiVersion: "v1alpha" } });

      player.current = new PcmPlayer(24000);
      stream.current = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 } });

      session.current = await ai.live.connect({
        model: tok.model,
        // The token locks the real config server-side; this mirrors it for the SDK.
        config: { responseModalities: [Modality.AUDIO], inputAudioTranscription: {}, outputAudioTranscription: {} },
        callbacks: {
          onopen: () => setStatus("live"),
          onmessage: (m) => void handleMessage(m),
          onerror: (e) => {
            setError(e.message || "Live connection error");
            setStatus("error");
          },
          onclose: () => setStatus((s) => (s === "live" || s === "connecting" ? "idle" : s)),
        },
      });

      micCtx.current = new AudioContext();
      await micCtx.current.audioWorklet.addModule("/pcm-recorder-worklet.js");
      const src = micCtx.current.createMediaStreamSource(stream.current);
      const node = new AudioWorkletNode(micCtx.current, "pcm-recorder");
      const rate = micCtx.current.sampleRate;
      let buffer: Float32Array[] = [];
      let count = 0;
      node.port.onmessage = (ev: MessageEvent<Float32Array>) => {
        buffer.push(ev.data);
        count += ev.data.length;
        if (count < rate / 10) return; // ~100 ms chunks
        const merged = new Float32Array(count);
        let o = 0;
        for (const b of buffer) {
          merged.set(b, o);
          o += b.length;
        }
        buffer = [];
        count = 0;
        const pcm = floatTo16kPcm(merged, rate);
        session.current?.sendRealtimeInput({ audio: { data: bytesToBase64(new Uint8Array(pcm.buffer)), mimeType: "audio/pcm;rate=16000" } });
      };
      src.connect(node);
      // greet the caller so they don't have to speak first
      session.current.sendClientContent({ turns: "The caller has connected. Greet them briefly in Urdu and English and ask your first question.", turnComplete: true });
    } catch (e) {
      await cleanup();
      setError((e as Error).message);
      setStatus("error");
    }
  };

  const stop = async () => {
    await cleanup();
    setStatus("idle");
  };

  return { status, lines, error, start, stop };
}
