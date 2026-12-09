"use client";
// RescueGrid by InitialCommitSiri — /command: live command dashboard.
import { useEffect, useRef, useState } from "react";
import { Header } from "@/components/Header";
import { HealthStrip } from "@/components/command/HealthStrip";
import { IncidentCard } from "@/components/command/IncidentCard";
import { SitrepPanel } from "@/components/command/SitrepPanel";
import { TeamsPanel } from "@/components/command/TeamsPanel";
import { MapView, mapProviderName } from "@/components/map/MapView";
import { api } from "@/lib/api";
import { useLang } from "@/lib/i18n";
import { PoweredBy } from "@/lib/powered";
import { useLiveState } from "@/lib/useLiveState";
import type { HazardConfig } from "@/types/contracts";

function Section({ title, right, children, tools }: { title: string; right?: React.ReactNode; children: React.ReactNode; tools?: string[] }) {
  return (
    <section className="border-b border-line">
      <div className="flex items-center gap-2 bg-canvas px-3 py-1.5">
        <h2 className="text-[11px] font-semibold tracking-wide text-ink-2 uppercase">{title}</h2>
        {right && <div className="ml-auto">{right}</div>}
      </div>
      {tools && <PoweredBy tools={tools} className="px-3 pt-1.5" />}
      {children}
    </section>
  );
}

export default function CommandPage() {
  const { t, lang } = useLang();
  const { state, source, error, loading, refresh } = useLiveState(2000);
  const [extent, setExtent] = useState<GeoJSON.FeatureCollection | null>(null);
  const [buildings, setBuildings] = useState<GeoJSON.FeatureCollection | null>(null);
  const [showBuildings, setShowBuildings] = useState(true);
  const [selected, setSelected] = useState<string | null>(null);
  const [busy, setBusy] = useState<"dispatch" | "reset" | null>(null);
  const [actionErr, setActionErr] = useState<string | null>(null);
  const [flash, setFlash] = useState(false);
  const lastVersion = useRef<number | null>(null);

  const [hazardCfg, setHazardCfg] = useState<HazardConfig | null>(null);
  const [scenario, setScenario] = useState<{ title_en: string; title_ur: string } | null>(null);
  const hazard = state.plan?.hazard ?? null;

  useEffect(() => {
    api.seed().then((s) => setScenario(s.scenario ?? null)).catch(() => setScenario(null));
  }, []);

  useEffect(() => {
    if (!hazard) return;
    api.hazards().then((all) => setHazardCfg(all.find((h) => h.id === hazard) ?? null)).catch(() => setHazardCfg(null));
    api.geo(hazard, "extent").then(setExtent).catch(() => setExtent(null));
    api.geo(hazard, "buildings").then(setBuildings).catch(() => setBuildings(null));
  }, [hazard]);

  // flash the plan badge whenever plan_version changes
  const version = state.plan?.plan_version ?? null;
  useEffect(() => {
    if (version == null) return;
    if (lastVersion.current != null && version !== lastVersion.current) {
       
      setFlash(true);
      const id = setTimeout(() => setFlash(false), 1700);
      lastVersion.current = version;
      return () => clearTimeout(id);
    }
    lastVersion.current = version;
  }, [version]);

  const act = async (kind: "dispatch" | "reset") => {
    setBusy(kind);
    setActionErr(null);
    try {
      if (kind === "dispatch") await api.dispatch();
      else await api.reset(true);
      await refresh();
    } catch (e) {
      setActionErr((e as Error).message);
    } finally {
      setBusy(null);
    }
  };

  const open = state.incidents.filter((i) => i.status !== "resolved");
  const resolved = state.incidents.filter((i) => i.status === "resolved");
  const teamById = Object.fromEntries(state.teams.map((tm) => [tm.id, tm]));
  const unassigned = state.plan?.unassigned ?? [];

  return (
    <div className="flex h-dvh flex-col">
      <Header />
      <div className="flex min-h-0 flex-1 flex-col lg:flex-row">
        <div className="relative h-[45vh] min-h-0 lg:h-auto lg:flex-1">
          <MapView
            extent={extent}
            buildings={buildings}
            showBuildings={showBuildings}
            incidents={state.incidents}
            teams={state.teams}
            assignments={state.assignments}
            selectedId={selected}
            onSelect={setSelected}
          />
          <div className="pointer-events-none absolute top-2 right-2 z-[500] items-end flex max-w-[70%] flex-col gap-1">
            <div className="pointer-events-auto rounded bg-paper/95 px-2.5 py-1.5 text-[11px] shadow">
              <div className={`mb-1 font-semibold text-ink ${lang === "ur" ? "urdu" : ""}`}>{(lang === "ur" ? scenario?.title_ur : scenario?.title_en) ?? hazardCfg?.display_name_en ?? "—"}</div>
              <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-ink-2">
                <span className="flex items-center gap-1"><span className="inline-block h-2.5 w-3.5 bg-water/40 ring-1 ring-water" /> {hazardCfg?.satellite_layer ? `${hazardCfg.display_name_en} extent (satellite)` : "No satellite layer"}</span>
                <label className="flex cursor-pointer items-center gap-1">
                  <input type="checkbox" checked={showBuildings} onChange={(e) => setShowBuildings(e.target.checked)} className="accent-signal" />
                  <span className="inline-block h-2.5 w-3.5 bg-gradient-to-r from-[#ffd8a8] to-[#d9480f]" /> Buildings at risk
                </label>
                <span className="flex items-center gap-1"><span className="inline-block w-4 border-t-2 border-ink" /> road</span>
                <span className="flex items-center gap-1"><span className="inline-block w-4 border-t-2 border-dashed border-ink" /> boat</span>
              </div>
            </div>
            <PoweredBy className="pointer-events-auto" tools={[mapProviderName, "Earth Engine (Sentinel-1 SAR)", "Open Buildings"]} />
          </div>
        </div>

        <aside className="flex min-h-0 w-full flex-col border-l border-line bg-paper lg:w-[400px]">
          <div className={`flex items-center gap-2 border-b border-line px-3 py-2 ${flash ? "plan-flash" : ""}`}>
            <div>
              <div className="text-[10px] tracking-wide text-muted uppercase">{t("plan")}</div>
              <div className="tabular font-mono text-lg leading-none font-semibold">v{version ?? 0}</div>
            </div>
            <div className="min-w-0 flex-1 truncate text-[11px] text-muted" title={state.plan?.trigger ?? ""}>
              {state.plan?.trigger?.replace(/_/g, " ") ?? "—"}
              {unassigned.length > 0 && <span className="ml-1 font-medium text-p1">· {unassigned.length} {t("unassigned").toLowerCase()}</span>}
            </div>
            <button
              onClick={() => act("dispatch")}
              disabled={busy !== null}
              className="rounded bg-signal px-3 py-1.5 text-sm font-medium text-white shadow-sm hover:bg-[#c2410c] disabled:opacity-60"
            >
              {busy === "dispatch" ? t("dispatching") : t("dispatch")}
            </button>
          </div>
          <PoweredBy tools={["OR-Tools (vehicle routing)", "Routes API", "ADK DispatchAgent"]} className="px-3 pt-1.5" />
          <HealthStrip liveSource={source} />
          {(error || actionErr) && <div className="bg-[#fff5f5] px-3 py-1.5 text-xs text-p1">{actionErr ?? error}</div>}

          <div className="min-h-0 flex-1 overflow-y-auto">
            <Section
              title={`${t("incidents")} · ${open.length}`}
              tools={["Gemini (multimodal triage)", "ADK Intake/Verify/Triage agents", source === "firestore" ? "Firestore listeners" : "FastAPI on Cloud Run"]}
            >
              {loading && <p className="px-3 py-3 text-xs text-muted">Loading…</p>}
              {!loading && open.length === 0 && (
                <p className="px-3 py-3 text-xs text-muted">No open incidents. Send one from the Report page, or reset the demo.</p>
              )}
              {open.map((inc) => (
                <IncidentCard
                  key={inc.id}
                  inc={inc}
                  team={inc.assigned_team ? teamById[inc.assigned_team] : undefined}
                  selected={selected === inc.id}
                  onClick={() => setSelected(selected === inc.id ? null : inc.id)}
                />
              ))}
              {resolved.length > 0 && <div className="px-3 py-1 text-[11px] text-muted">{resolved.length} resolved</div>}
            </Section>
            <Section title={t("teams")} tools={["Firebase Cloud Messaging", "Firestore"]}>
              <TeamsPanel teams={state.teams} assignments={state.assignments} />
            </Section>
            <Section title={t("sitrep")} tools={["Gemini (bilingual sitrep)", "ADK SitrepAgent"]}>
              <SitrepPanel sitrep={state.sitrep} onDone={refresh} />
            </Section>
            <div className="px-3 py-3">
              <button onClick={() => act("reset")} disabled={busy !== null} className="text-xs text-muted underline hover:text-ink disabled:opacity-50">
                {busy === "reset" ? "Resetting…" : t("resetDemo")}
              </button>
            </div>
          </div>
          <div className="border-t border-line px-3 py-1.5 text-[10px] text-muted">RescueGrid by InitialCommitSiri</div>
        </aside>
      </div>
    </div>
  );
}
