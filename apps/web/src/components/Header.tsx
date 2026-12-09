"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useLang } from "@/lib/i18n";
import { usePowered } from "@/lib/powered";

const NAV = [
  { href: "/command/", key: "command" },
  { href: "/report/", key: "report" },
  { href: "/team/?id=boat-1", key: "team" },
  { href: "/hazards/", key: "hazards" },
] as const;

export function Header() {
  const { t, lang, setLang } = useLang();
  const { on, toggle } = usePowered();
  const path = usePathname();
  return (
    <header className="z-20 flex h-12 shrink-0 items-center gap-4 border-b border-line bg-paper px-3 sm:px-4">
      <Link href="/" className="flex items-baseline gap-1.5 whitespace-nowrap">
        <span className="text-[15px] font-semibold tracking-tight text-ink">
          Rescue<span className="text-signal">Grid</span>
        </span>
        <span className="hidden text-xs text-muted sm:inline">by InitialCommitSiri</span>
      </Link>
      <nav className="flex min-w-0 flex-1 items-center gap-0.5 overflow-x-auto text-sm">
        {NAV.map((n) => {
          const active = path?.startsWith(n.href.split("?")[0].replace(/\/$/, ""));
          return (
            <Link
              key={n.key}
              href={n.href}
              className={`rounded px-2 py-1 whitespace-nowrap ${active ? "bg-canvas font-medium text-ink" : "text-ink-2 hover:bg-canvas"}`}
            >
              {t(n.key)}
            </Link>
          );
        })}
      </nav>
      <label className="hidden cursor-pointer items-center gap-1.5 text-xs text-ink-2 md:flex">
        <input type="checkbox" checked={on} onChange={toggle} className="accent-water" />
        {t("poweredBy")}
      </label>
      <button
        onClick={() => setLang(lang === "en" ? "ur" : "en")}
        className="rounded border border-line px-2 py-1 text-xs font-medium text-ink-2 hover:bg-canvas"
        aria-label="Switch language"
      >
        {lang === "en" ? "اردو" : "English"}
      </button>
    </header>
  );
}
