"use client";
// RescueGrid by InitialCommitSiri — /hazards: one engine, many hazard configs.
import { useEffect, useState } from "react";
import { Footer } from "@/components/Footer";
import { Header } from "@/components/Header";
import { api } from "@/lib/api";
import { useLang } from "@/lib/i18n";
import { PoweredBy } from "@/lib/powered";
import type { HazardConfig } from "@/types/contracts";

export default function HazardsPage() {
  const { t, lang } = useLang();
  const [hazards, setHazards] = useState<HazardConfig[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    api.hazards().then(setHazards).catch((e) => setErr(e.message));
  }, []);
  return (
    <div className="flex min-h-dvh flex-col">
      <Header />
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-8">
        <h1 className="text-2xl font-semibold tracking-tight">{t("hazards")}</h1>
        <p className="mt-1 max-w-2xl text-sm text-ink-2">
          The pipeline (report → verify → prioritise → dispatch → re-plan) is hazard-agnostic. Each hazard is one YAML file: triage
          fields Gemini must extract, a severity rubric, team types, the satellite layer, priority weights and access rules.
        </p>
        <PoweredBy tools={["Gemini structured output", "Earth Engine", "OR-Tools"]} className="mt-2" />
        {err && <p className="mt-4 text-sm text-p1">{err}</p>}
        {!hazards && !err && <p className="mt-4 text-sm text-muted">Loading…</p>}
        <div className="mt-6 grid gap-4 md:grid-cols-2">
          {hazards?.map((h) => (
            <article key={h.id} className={`rounded border bg-paper p-4 ${h.status === "live" ? "border-signal" : "border-line"}`}>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h2 className="text-lg font-semibold">{lang === "ur" ? <span className="urdu">{h.display_name_ur}</span> : h.display_name_en}</h2>
                  <p className="text-xs text-muted">{h.id}.yaml</p>
                </div>
                <span className={`rounded-sm px-2 py-0.5 text-xs font-medium ${h.status === "live" ? "bg-signal text-white" : "bg-canvas text-ink-2"}`}>
                  {h.status === "live" ? t("live") : t("preview")}
                </span>
              </div>
              <p className="mt-2 text-sm text-ink-2">{lang === "ur" ? <span className="urdu">{h.description_ur}</span> : h.description_en}</p>
              <dl className="mt-3 space-y-2 text-[12px]">
                <div>
                  <dt className="font-medium text-ink">Triage fields (Gemini structured output)</dt>
                  <dd className="mt-0.5 flex flex-wrap gap-1">
                    {Object.entries((h.triage_fields.properties ?? {}) as Record<string, { enum?: string[]; type?: string }>).map(([k, v]) => (
                      <code key={k} className="rounded bg-canvas px-1.5 py-0.5 font-mono text-[11px]">
                        {k}: {v.enum ? v.enum.join("|") : v.type}
                      </code>
                    ))}
                  </dd>
                </div>
                <div>
                  <dt className="font-medium text-ink">Teams</dt>
                  <dd className="text-ink-2">{h.team_types.map((tt) => `${tt.type} (${tt.travel_modes.join("/")}, cap ${tt.capacity})`).join(" · ")}</dd>
                </div>
                <div>
                  <dt className="font-medium text-ink">Satellite layer</dt>
                  <dd className="text-ink-2">{h.satellite_layer?.source_en ?? "none — road network only"}</dd>
                </div>
                <div>
                  <dt className="font-medium text-ink">Access rules</dt>
                  <dd className="text-ink-2">
                    {h.access_rules.map((r) => `${r.when === "hazard_field_equals" ? `${r.field} = ${String(r.equals)}` : r.when.replace("_", " ")} → needs ${r.require_skills.join(", ")}`).join(" · ")}
                  </dd>
                </div>
                <div>
                  <dt className="font-medium text-ink">Priority weights</dt>
                  <dd className="tabular font-mono text-[11px] text-ink-2">
                    sev {h.priority_weights.severity} · people {h.priority_weights.people} · vuln {h.priority_weights.vulnerable} · wait {h.priority_weights.minutes_waiting} · sat {h.priority_weights.satellite_confirmed}
                  </dd>
                </div>
              </dl>
            </article>
          ))}
        </div>
      </main>
      <Footer />
    </div>
  );
}
