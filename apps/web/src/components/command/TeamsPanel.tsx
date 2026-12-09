"use client";
import Link from "next/link";
import { teamColor } from "@/lib/format";
import { useLang } from "@/lib/i18n";
import type { Assignment, Team } from "@/types/contracts";

const STATUS_DOT: Record<string, string> = { available: "#2b8a3e", en_route: "#e8590c", on_scene: "#c92a2a", offline: "#9ca3af" };

export function TeamsPanel({ teams, assignments }: { teams: Team[]; assignments: Assignment[] }) {
  const { t } = useLang();
  return (
    <div className="divide-y divide-line">
      {teams.map((team) => {
        const a = assignments.find((x) => x.team_id === team.id);
        return (
          <div key={team.id} className="flex items-center gap-2 px-3 py-2 text-[13px]">
            <span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: STATUS_DOT[team.status] }} title={team.status} />
            <Link href={`/team/?id=${team.id}`} className="font-medium hover:underline" style={{ color: teamColor(team.type) }}>
              {team.name}
            </Link>
            <span className="ml-auto text-[11px] text-muted">
              {team.status.replace("_", " ")} · {a ? `${a.stops.length} ${a.stops.length === 1 ? "stop" : "stops"}` : "—"} · cap {team.capacity}
            </span>
          </div>
        );
      })}
      {teams.length === 0 && <p className="px-3 py-2 text-xs text-muted">{t("noAssignment")}</p>}
    </div>
  );
}
