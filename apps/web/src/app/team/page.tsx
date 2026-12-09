"use client";
// RescueGrid by InitialCommitSiri — /team?id=: field team assignment view (works on a phone).
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Header } from "@/components/Header";
import { PushOptIn } from "@/components/team/PushOptIn";
import { MapView } from "@/components/map/MapView";
import { api } from "@/lib/api";
import { hazardFieldsText, navUrl, priorityColor, teamColor } from "@/lib/format";
import { useLang } from "@/lib/i18n";
import { PoweredBy } from "@/lib/powered";
import { useLiveState } from "@/lib/useLiveState";
import type { Team } from "@/types/contracts";

function TeamView() {
  const params = useSearchParams();
  const id = params.get("id") ?? "boat-1";
  const { t, lang } = useLang();
  const { state, error, refresh } = useLiveState(2000);
  const [busy, setBusy] = useState<string | null>(null);
  const [actionErr, setActionErr] = useState<string | null>(null);
  const [lastVersion, setLastVersion] = useState<number | null>(null);
  const [changed, setChanged] = useState(false);

  const team = state.teams.find((x) => x.id === id);
  const assignment = state.assignments.find((a) => a.team_id === id);
  const incById = Object.fromEntries(state.incidents.map((i) => [i.id, i]));
  const stops = (assignment?.stops ?? []).filter((s) => incById[s.incident_id]?.status !== "resolved");

  useEffect(() => {
    const v = assignment?.plan_version ?? null;
    if (v != null && lastVersion != null && v !== lastVersion) {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setChanged(true);
      if (typeof navigator !== "undefined" && "vibrate" in navigator) navigator.vibrate?.(200);
    }
    if (v != null) setLastVersion(v);
  }, [assignment?.plan_version, lastVersion]);

  const setStatus = async (status: Team["status"]) => {
    setBusy(status);
    setActionErr(null);
    setChanged(false);
    try {
      await api.teamStatus(id, status, status === "available" || status === "on_scene" ? stops[0]?.incident_id : undefined);
      await refresh();
    } catch (e) {
      setActionErr((e as Error).message);
    } finally {
      setBusy(null);
    }
  };

  if (!team) {
    return (
      <main className="p-4 text-sm">
        {error ? <p className="text-p1">{error}</p> : <p className="text-muted">Loading team {id}…</p>}
        <div className="mt-3 flex gap-2">
          {state.teams.map((tm) => (
            <a key={tm.id} href={`/team/?id=${tm.id}`} className="rounded border border-line px-2 py-1">
              {tm.name}
            </a>
          ))}
        </div>
      </main>
    );
  }

  const BTN: Array<[Team["status"], string]> = [
    ["en_route", t("enRoute")],
    ["on_scene", t("onScene")],
    ["available", t("resolved")],
    ["offline", t("offline")],
  ];

  return (
    <main className="mx-auto flex w-full max-w-xl flex-1 flex-col">
      <div className="border-b border-line bg-paper px-4 py-3">
        <div className="flex items-center gap-2">
          <span className="h-3 w-3 rounded-full" style={{ background: teamColor(team.type) }} />
          <h1 className="text-lg font-semibold">{team.name}</h1>
          <span className="ml-auto rounded bg-canvas px-2 py-0.5 text-xs uppercase">{team.status.replace("_", " ")}</span>
        </div>
        <p className="mt-0.5 text-xs text-muted">
          {team.skills.join(" · ")} · capacity {team.capacity} · plan v{assignment?.plan_version ?? state.plan?.plan_version ?? 0}
        </p>
        {changed && <p className="mt-2 rounded bg-signal px-2 py-1 text-sm font-medium text-white">Plan updated — check your stops.</p>}
        <PushOptIn teamId={id} />
        <PoweredBy tools={["Firestore listeners", "Firebase Cloud Messaging", "Google Maps navigation"]} className="mt-2" />
      </div>

      <div className="h-56 border-b border-line">
        <MapView
          incidents={stops.map((s) => incById[s.incident_id]).filter(Boolean)}
          teams={[team]}
          assignments={assignment ? [assignment] : []}
          center={stops[0] ? { lat: stops[0].lat ?? team.location.lat, lng: stops[0].lng ?? team.location.lng } : team.location}
          zoom={12}
          showBuildings={false}
        />
      </div>

      <section className="flex-1 bg-paper">
        <h2 className="bg-canvas px-4 py-1.5 text-[11px] font-semibold tracking-wide text-ink-2 uppercase">{t("yourStops")}</h2>
        {stops.length === 0 && <p className="px-4 py-4 text-sm text-muted">{t("noAssignment")}</p>}
        <ol>
          {stops.map((s, i) => {
            const inc = incById[s.incident_id];
            if (!inc) return null;
            return (
              <li key={s.incident_id} className="flex gap-3 border-b border-line px-4 py-3">
                <span className="tabular flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-sm font-semibold text-white" style={{ background: priorityColor(inc.priority?.score) }}>
                  {i + 1}
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2 text-xs text-muted">
                    <span className="font-medium text-ink">ETA {Math.round(s.eta_min)} min</span>
                    <span>· {s.travel_mode === "boat" ? "boat leg" : "road"}</span>
                    <span>· {inc.triage?.people_count} {t("people")}</span>
                  </div>
                  {lang === "ur" ? <p className="urdu text-sm">{inc.triage?.summary_ur}</p> : <p className="text-sm leading-snug">{inc.triage?.summary_en}</p>}
                  <p className="mt-0.5 text-[11px] text-muted">{hazardFieldsText(inc)}</p>
                </div>
                <a
                  href={navUrl(inc.location.lat, inc.location.lng)}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="self-center rounded bg-water px-3 py-2 text-sm font-medium text-white"
                >
                  {t("navigate")}
                </a>
              </li>
            );
          })}
        </ol>
      </section>

      <div className="sticky bottom-0 grid grid-cols-2 gap-2 border-t border-line bg-paper p-3 sm:grid-cols-4">
        {BTN.map(([st, label]) => (
          <button
            key={st}
            onClick={() => setStatus(st)}
            disabled={busy !== null || team.status === st}
            className={`rounded px-2 py-3 text-sm font-medium disabled:opacity-50 ${
              st === "available" ? "bg-[#2b8a3e] text-white" : st === "offline" ? "border border-line text-ink-2" : "bg-ink text-white"
            }`}
          >
            {busy === st ? "…" : label}
          </button>
        ))}
      </div>
      {actionErr && <p className="bg-[#fff5f5] px-4 py-2 text-xs text-p1">{actionErr}</p>}
    </main>
  );
}

export default function TeamPage() {
  return (
    <div className="flex min-h-dvh flex-col">
      <Header />
      <Suspense fallback={<p className="p-4 text-sm text-muted">Loading…</p>}>
        <TeamView />
      </Suspense>
    </div>
  );
}
