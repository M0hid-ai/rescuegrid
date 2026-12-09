"use client";
// RescueGrid by InitialCommitSiri — landing.
import Link from "next/link";
import { Footer } from "@/components/Footer";
import { Header } from "@/components/Header";
import { useLang } from "@/lib/i18n";

const CARDS = [
  { href: "/command/", en: "Command dashboard", ur: "کمانڈ ڈیش بورڈ", body: "Map, ranked incidents, teams, routes and the live re-plan.", tools: "Maps · Firestore · OR-Tools" },
  { href: "/report/", en: "Report an emergency", ur: "ہنگامی اطلاع دیں", body: "Photo or live Urdu/English voice. Location from GPS, EXIF or a pin.", tools: "Gemini · Gemini Live · ADK" },
  { href: "/team/?id=boat-1", en: "Field team view", ur: "ٹیم کا صفحہ", body: "Ordered stops, one-tap Google Maps navigation, status buttons.", tools: "FCM · Firestore · Maps" },
  { href: "/hazards/", en: "Hazard engine", ur: "آفات کا انجن", body: "One pipeline, config per hazard: flood live; quake, heat, crash ready.", tools: "Earth Engine · config YAML" },
];

export default function Home() {
  const { lang } = useLang();
  return (
    <div className="flex min-h-dvh flex-col">
      <Header />
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-10">
        <p className="text-sm font-medium text-signal">Punjab river floods · Aug–Sep 2025 demo</p>
        <h1 className="mt-2 max-w-3xl text-3xl leading-tight font-semibold tracking-tight text-ink sm:text-4xl">
          RescueGrid turns thousands of panicked messages into a ranked, routed rescue plan — and re-plans the moment something changes.
        </h1>
        <p className="urdu mt-3 max-w-3xl text-lg text-ink-2">
          ریسکیو گرڈ ہزاروں پیغامات کو ترجیحی فہرست اور ریسکیو ٹیموں کے راستوں میں بدلتا ہے۔
        </p>
        <ol className="mt-8 grid gap-3 text-sm text-ink-2 sm:grid-cols-5">
          {["Report (photo / voice)", "Verify (satellite radar)", "Prioritise (score + why)", "Dispatch (OR-Tools)", "Re-plan (live)"].map((s, i) => (
            <li key={s} className="rounded border border-line bg-paper px-3 py-2">
              <span className="tabular mr-1 font-mono text-signal">{i + 1}</span> {s}
            </li>
          ))}
        </ol>
        <div className="mt-8 grid gap-3 sm:grid-cols-2">
          {CARDS.map((c) => (
            <Link key={c.href} href={c.href} className="group rounded border border-line bg-paper p-4 hover:border-ink-2">
              <div className="flex items-baseline justify-between">
                <h2 className="font-semibold text-ink group-hover:underline">{lang === "ur" ? <span className="urdu">{c.ur}</span> : c.en}</h2>
                <span className="text-[11px] text-muted">{c.tools}</span>
              </div>
              <p className="mt-1 text-sm text-ink-2">{c.body}</p>
            </Link>
          ))}
        </div>
      </main>
      <Footer />
    </div>
  );
}
