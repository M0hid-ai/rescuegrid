"use client";
import { mediaUrl } from "@/lib/config";
import { hazardFieldsText, priorityColor, priorityLabel, timeAgo } from "@/lib/format";
import { useLang } from "@/lib/i18n";
import type { Incident, Team } from "@/types/contracts";

const SOURCE_LABEL: Record<string, string> = { photo: "Photo", voice: "Voice", text: "Text" };

export function IncidentCard({ inc, team, selected, onClick }: { inc: Incident; team?: Team; selected: boolean; onClick: () => void }) {
  const { t, lang } = useLang();
  const score = inc.priority?.score;
  const thumb = inc.source === "photo" ? mediaUrl(inc.media_url) : null;
  const resolved = inc.status === "resolved";
  return (
    <button
      onClick={onClick}
      className={`w-full border-b border-line px-3 py-2.5 text-left transition-colors ${selected ? "bg-[#fff4e6]" : "bg-paper hover:bg-canvas"} ${resolved ? "opacity-60" : ""}`}
    >
      <div className="flex gap-2.5">
        <div className="flex w-9 shrink-0 flex-col items-center gap-1">
          <span className="tabular flex h-7 w-7 items-center justify-center rounded-full text-xs font-semibold text-white" style={{ background: resolved ? "#9ca3af" : priorityColor(score) }}>
            {inc.priority?.rank ?? "–"}
          </span>
          <span className="tabular font-mono text-[10px] text-muted">{score != null ? score.toFixed(2) : ""}</span>
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-1.5 text-[11px] text-muted">
            <span className="font-medium" style={{ color: priorityColor(score) }}>{priorityLabel(score)}</span>
            <span>·</span>
            <span>{SOURCE_LABEL[inc.source]}</span>
            <span>·</span>
            <span>{timeAgo(inc.created_at)}</span>
            <span className="ml-auto rounded bg-canvas px-1.5 py-px text-[10px] uppercase tracking-wide text-ink-2">{inc.status.replace("_", " ")}</span>
          </div>
          {lang === "ur" ? (
            <p className="urdu mt-0.5 text-[13px] text-ink">{inc.triage?.summary_ur}</p>
          ) : (
            <p className="mt-0.5 text-[13px] leading-snug text-ink">{inc.triage?.summary_en}</p>
          )}
          <div className="mt-1 flex flex-wrap items-center gap-1.5 text-[11px]">
            {inc.verification?.satellite_confirmed ? (
              <span className="rounded-sm bg-water px-1.5 py-px font-medium text-white">{t("satConfirmed")}</span>
            ) : (
              <span className="rounded-sm border border-line px-1.5 py-px text-muted">{t("notConfirmed")}</span>
            )}
            <span className="text-ink-2">
              {inc.triage?.people_count ?? "?"} {t("people")}
            </span>
            {(inc.triage?.vulnerable ?? []).map((v) => (
              <span key={v} className="rounded-sm bg-[#fff0f6] px-1.5 py-px text-[#a61e4d]">{v}</span>
            ))}
            {team && <span className="ml-auto font-medium text-ink">→ {team.name.split(" ")[0]}</span>}
          </div>
          {selected && (
            <div className="mt-2 space-y-1.5 border-t border-line pt-2 text-[12px] text-ink-2">
              {thumb && (
                // eslint-disable-next-line @next/next/no-img-element
                <img src={thumb} alt="Reported scene" className="max-h-40 w-full rounded object-cover" />
              )}
              <p className="text-muted">{hazardFieldsText(inc)}</p>
              {lang === "ur" ? <p className="urdu">{inc.priority?.rationale_ur}</p> : <p>{inc.priority?.rationale_en}</p>}
              {inc.transcript && <p className="italic text-muted">“{inc.transcript}”</p>}
              {inc.reporter_text && !inc.transcript && <p className="italic text-muted">“{inc.reporter_text}”</p>}
              <p className="font-mono text-[10px] text-muted">
                {inc.location.lat.toFixed(4)}, {inc.location.lng.toFixed(4)} · location from {inc.location.source} · {inc.verification?.buildings_nearby ?? 0} buildings within 750 m
              </p>
            </div>
          )}
        </div>
        {thumb && !selected && (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={thumb} alt="" className="h-12 w-12 shrink-0 rounded object-cover" />
        )}
      </div>
    </button>
  );
}
