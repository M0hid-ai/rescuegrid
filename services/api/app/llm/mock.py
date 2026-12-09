"""Deterministic mock Gemini outputs so the pipeline runs end to end with no key.

RescueGrid by InitialCommitSiri. Keyword rules understand roman Urdu + English.
Hazard-agnostic: hazard_fields are filled from the hazard's triage_fields schema,
with keyword hints used only when the field name/enum matches.
"""

from __future__ import annotations

import hashlib
import re

from app.models import HazardConfig

URDU_NUMBERS = {
    "ek": 1, "aik": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "panch": 5, "paanch": 5,
    "chay": 6, "chhe": 6, "saat": 7, "aath": 8, "nau": 9, "das": 10, "baara": 12, "barah": 12,
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "twelve": 12,
}

VULN_WORDS = {
    "child": ["child", "children", "kid", "bacha", "bachay", "bachche", "bache", "بچ"],
    "elderly": ["elderly", "old", "budha", "budhi", "buzurg", "amma", "abba", "بزرگ"],
    "pregnant": ["pregnant", "hamla", "hamila", "حاملہ"],
    "disabled": ["disabled", "wheelchair", "mazoor", "chal nahi", "معذور"],
    "injured": ["injured", "injury", "zakhmi", "bleeding", "khoon", "زخمی"],
    "sick": ["sick", "bemar", "beemar", "fever", "بیمار"],
}

LEVEL_WORDS = [
    ("roof", ["roof", "chhat", "chat par", "چھت"]),
    ("chest", ["chest", "seene", "seenay", "سینے"]),
    ("waist", ["waist", "kamar", "کمر"]),
    ("ankle", ["ankle", "takhne", "takhnay", "ٹخن"]),
]


def _has(text: str, words: list[str]) -> bool:
    return any(w in text for w in words)


def _people(text: str) -> int:
    m = re.search(r"\b(\d{1,3})\b", text)
    if m:
        return max(1, min(200, int(m.group(1))))
    for w, n in URDU_NUMBERS.items():
        if re.search(rf"\b{w}\b", text):
            return n
    return 2


def _field_value(name: str, spec: dict, text: str, seed: int):
    t = spec.get("type")
    enum = spec.get("enum")
    if enum:
        if "roof" in enum or "waist" in enum:  # level-like enum
            for level, words in LEVEL_WORDS:
                if level in enum and _has(text, words):
                    return level
        if "cut_off" in enum and _has(text, ["cut off", "kat", "rasta band", "road band", "کٹ"]):
            return "cut_off"
        return enum[min(len(enum) - 1, seed % len(enum))] if not text else enum[len(enum) // 2]
    if t == "boolean":
        if "roof" in name:
            return _has(text, LEVEL_WORDS[0][1])
        if "trapped" in name:
            return _has(text, ["trapped", "phanse", "phansay", "پھنس"])
        return False
    if t == "integer":
        return max(spec.get("minimum", 0), 1)
    return None


def mock_triage(hazard: HazardConfig, text: str | None, media_digest: str | None = None) -> dict:
    raw = (text or "").lower()
    seed = int(hashlib.sha1((media_digest or raw or "x").encode()).hexdigest(), 16)
    props = (hazard.triage_fields or {}).get("properties", {})
    hazard_fields = {k: _field_value(k, v, raw, seed) for k, v in props.items()}
    vulnerable = [k for k, words in VULN_WORDS.items() if _has(raw, words)]
    people = _people(raw) if raw else 1 + seed % 6

    severity = 2
    level = hazard_fields.get("water_level")
    severity = {"none": 1, "ankle": 2, "waist": 3, "chest": 4, "roof": 5}.get(level, severity)
    if hazard_fields.get("stranded_on_roof"):
        severity = max(severity, 5)
    if vulnerable:
        severity = min(5, severity + (1 if severity < 4 else 0))
    if "injured" in vulnerable:
        severity = max(severity, 3)

    vuln_en = ", ".join(vulnerable) if vulnerable else "no vulnerable people reported"
    summary_en = f"{people} people need help ({vuln_en}); severity {severity}/5 [mock triage]."
    summary_ur = f"{people} افراد کو مدد درکار ہے؛ شدت {severity}/5 [فرضی جائزہ]۔"
    return {
        "hazard_fields": hazard_fields,
        "people_count": people,
        "vulnerable": vulnerable,
        "severity": severity,
        "confidence": 0.5,
        "summary_en": summary_en,
        "summary_ur": summary_ur,
    }


def mock_rationale(facts: dict) -> dict:
    parts_en, parts_ur = [], []
    parts_en.append(f"severity {facts['severity']}/5")
    parts_ur.append(f"شدت {facts['severity']}/5")
    parts_en.append(f"{facts['people_count']} people")
    parts_ur.append(f"{facts['people_count']} افراد")
    if facts.get("vulnerable"):
        parts_en.append("vulnerable: " + ", ".join(facts["vulnerable"]))
        parts_ur.append(f"{len(facts['vulnerable'])} کمزور افراد")
    if facts.get("satellite_confirmed"):
        parts_en.append("inside the satellite hazard extent")
        parts_ur.append("سیٹلائٹ سے تصدیق شدہ")
    parts_en.append(f"waiting {int(facts.get('minutes_waiting', 0))} min")
    parts_ur.append(f"{int(facts.get('minutes_waiting', 0))} منٹ سے انتظار")
    return {
        "rationale_en": f"Score {facts['score']:.2f}: " + "; ".join(parts_en) + ".",
        "rationale_ur": f"اسکور {facts['score']:.2f}: " + "، ".join(parts_ur) + "۔",
    }


def mock_sitrep(hazard: HazardConfig, stats: dict, top: list[dict]) -> dict:
    lead_en = top[0]["summary_en"] if top else "No open incidents."
    en = (
        f"{hazard.display_name_en} situation report. {stats['open']} open incidents, "
        f"{stats['assigned']} assigned to teams, {stats['resolved']} resolved. "
        f"An estimated {stats['people_at_risk']} people are still at risk. Highest priority: {lead_en}"
    )
    ur = (
        f"{hazard.display_name_ur} کی صورتحال۔ {stats['open']} کھلے واقعات، {stats['assigned']} ٹیموں کو سونپے گئے، "
        f"{stats['resolved']} حل ہو گئے۔ اندازاً {stats['people_at_risk']} افراد اب بھی خطرے میں ہیں۔"
    )
    return {"text_en": en, "text_ur": ur}
