"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import { useLang } from "@/lib/i18n";
import type { Sitrep } from "@/types/contracts";

export function SitrepPanel({ sitrep, onDone }: { sitrep: Sitrep | null; onDone?: () => void }) {
  const { t, lang } = useLang();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const run = async () => {
    setBusy(true);
    setErr(null);
    try {
      await api.sitrep();
      onDone?.();
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="px-3 py-2.5 text-[13px]">
      {sitrep ? (
        <>
          <div className="mb-1.5 grid grid-cols-4 gap-1 text-center">
            {(
              [
                ["open", sitrep.stats.open],
                ["assigned", sitrep.stats.assigned],
                ["resolved", sitrep.stats.resolved],
                ["at risk", sitrep.stats.people_at_risk],
              ] as const
            ).map(([k, v]) => (
              <div key={k} className="rounded bg-canvas py-1">
                <div className="tabular text-base font-semibold">{v}</div>
                <div className="text-[10px] uppercase text-muted">{k}</div>
              </div>
            ))}
          </div>
          {lang === "ur" ? <p className="urdu text-ink">{sitrep.text_ur}</p> : <p className="leading-snug text-ink">{sitrep.text_en}</p>}
          <p className="mt-1 text-[11px] text-muted">{timeAgo(sitrep.created_at)}</p>
        </>
      ) : (
        <p className="text-muted">No situation report yet.</p>
      )}
      <button onClick={run} disabled={busy} className="mt-2 rounded border border-line px-2.5 py-1 text-xs font-medium hover:bg-canvas disabled:opacity-50">
        {busy ? "…" : t("newSitrep")}
      </button>
      {err && <p className="mt-1 text-xs text-p1">{err}</p>}
    </div>
  );
}
