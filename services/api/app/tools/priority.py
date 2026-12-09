"""Deterministic priority scoring. RescueGrid by InitialCommitSiri.

score = w_sev*sev_n + w_people*people_n + w_vuln*vuln_n + w_wait*wait_n + w_sat*sat
Each term is normalised to 0..1; weights come from the hazard config and are
re-normalised so the score is always in 0..1.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.models import PriorityWeights


@dataclass(frozen=True)
class PriorityBreakdown:
    score: float
    severity: float
    people: float
    vulnerable: float
    minutes_waiting: float
    satellite_confirmed: float

    def as_dict(self) -> dict:
        return {
            "score": self.score,
            "terms": {
                "severity": self.severity,
                "people": self.people,
                "vulnerable": self.vulnerable,
                "minutes_waiting": self.minutes_waiting,
                "satellite_confirmed": self.satellite_confirmed,
            },
        }


def _clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


def compute_priority(
    severity: int,
    people_count: int,
    vulnerable_count: int,
    minutes_waiting: float,
    satellite_confirmed: bool,
    weights: PriorityWeights,
) -> PriorityBreakdown:
    """Tool: compute a 0..1 priority score from triage + verification facts."""
    sev_n = _clamp((int(severity) - 1) / 4.0)
    people_n = _clamp(people_count / float(weights.people_cap or 10))
    vuln_n = _clamp(vulnerable_count / float(weights.vulnerable_cap or 3))
    wait_n = _clamp(minutes_waiting / float(weights.waiting_cap_min or 120))
    sat_n = 1.0 if satellite_confirmed else 0.0

    w = {
        "severity": weights.severity,
        "people": weights.people,
        "vulnerable": weights.vulnerable,
        "minutes_waiting": weights.minutes_waiting,
        "satellite_confirmed": weights.satellite_confirmed,
    }
    total = sum(w.values()) or 1.0
    terms = {
        "severity": w["severity"] / total * sev_n,
        "people": w["people"] / total * people_n,
        "vulnerable": w["vulnerable"] / total * vuln_n,
        "minutes_waiting": w["minutes_waiting"] / total * wait_n,
        "satellite_confirmed": w["satellite_confirmed"] / total * sat_n,
    }
    score = round(_clamp(sum(terms.values())), 4)
    return PriorityBreakdown(score=score, **{k: round(v, 4) for k, v in terms.items()})
