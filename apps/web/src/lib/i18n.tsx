"use client";
// RescueGrid by InitialCommitSiri — English / Urdu UI strings.
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

export type Lang = "en" | "ur";

const STRINGS = {
  appName: { en: "RescueGrid", ur: "ریسکیو گرڈ" },
  byline: { en: "by InitialCommitSiri", ur: "از InitialCommitSiri" },
  command: { en: "Command", ur: "کمانڈ" },
  report: { en: "Report", ur: "اطلاع دیں" },
  team: { en: "Team", ur: "ٹیم" },
  hazards: { en: "Hazards", ur: "آفات" },
  incidents: { en: "Incidents", ur: "واقعات" },
  teams: { en: "Teams", ur: "ٹیمیں" },
  dispatch: { en: "Dispatch teams", ur: "ٹیمیں روانہ کریں" },
  dispatching: { en: "Solving routes…", ur: "راستے طے ہو رہے ہیں…" },
  sitrep: { en: "Situation report", ur: "صورتحال کی رپورٹ" },
  newSitrep: { en: "Generate sitrep", ur: "نئی رپورٹ" },
  plan: { en: "Plan", ur: "منصوبہ" },
  satConfirmed: { en: "Satellite confirmed", ur: "سیٹلائٹ تصدیق" },
  notConfirmed: { en: "Outside satellite map", ur: "سیٹلائٹ نقشے سے باہر" },
  people: { en: "people", ur: "افراد" },
  unassigned: { en: "Unassigned", ur: "غیر تفویض" },
  poweredBy: { en: "Show Google tech", ur: "گوگل ٹیکنالوجی دکھائیں" },
  takePhoto: { en: "Take or upload a photo", ur: "تصویر لیں یا اپ لوڈ کریں" },
  describe: { en: "Describe what is happening (optional)", ur: "کیا ہو رہا ہے؟ (اختیاری)" },
  send: { en: "Send report", ur: "اطلاع بھیجیں" },
  sending: { en: "Sending…", ur: "بھیجا جا رہا ہے…" },
  location: { en: "Location", ur: "مقام" },
  locating: { en: "Finding your location…", ur: "آپ کا مقام معلوم کیا جا رہا ہے…" },
  locationFound: { en: "GPS location found", ur: "GPS مقام مل گیا" },
  locationDenied: { en: "GPS not available — tap the map to drop a pin, or use a photo with location", ur: "GPS دستیاب نہیں — نقشے پر نشان لگائیں" },
  speak: { en: "Tap to talk", ur: "بات کرنے کے لیے دبائیں" },
  stop: { en: "Stop", ur: "روکیں" },
  received: { en: "Help request received", ur: "مدد کی درخواست موصول ہو گئی" },
  receivedBody: { en: "Stay where you are if it is safe, keep your phone on. A rescue team is being assigned.", ur: "اگر محفوظ ہو تو اپنی جگہ رہیں، فون آن رکھیں۔ ریسکیو ٹیم مقرر کی جا رہی ہے۔" },
  anotherReport: { en: "Send another report", ur: "ایک اور اطلاع" },
  yourStops: { en: "Your stops", ur: "آپ کے مقامات" },
  navigate: { en: "Navigate", ur: "راستہ" },
  enRoute: { en: "En route", ur: "راستے میں" },
  onScene: { en: "On scene", ur: "موقع پر" },
  resolved: { en: "Done — available", ur: "مکمل — دستیاب" },
  offline: { en: "Offline", ur: "آف لائن" },
  noAssignment: { en: "No assignment yet. Stay available.", ur: "ابھی کوئی کام نہیں۔ دستیاب رہیں۔" },
  live: { en: "Live", ur: "فعال" },
  preview: { en: "Config preview", ur: "ترتیب کا نمونہ" },
  resetDemo: { en: "Reset demo", ur: "ڈیمو ری سیٹ" },
} as const;

export type StringKey = keyof typeof STRINGS;

const LangContext = createContext<{ lang: Lang; setLang: (l: Lang) => void; t: (k: StringKey) => string }>({
  lang: "en",
  setLang: () => {},
  t: (k) => STRINGS[k].en,
});

export function LangProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>("en");
  useEffect(() => {
    const saved = typeof window !== "undefined" ? (localStorage.getItem("rg-lang") as Lang | null) : null;
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (saved === "en" || saved === "ur") setLangState(saved);
  }, []);
  const setLang = (l: Lang) => {
    setLangState(l);
    localStorage.setItem("rg-lang", l);
  };
  const t = (k: StringKey) => STRINGS[k][lang];
  return <LangContext.Provider value={{ lang, setLang, t }}>{children}</LangContext.Provider>;
}

export const useLang = () => useContext(LangContext);
