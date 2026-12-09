import pytest

from app.hazards.loader import get_hazard
from app.tools.priority import compute_priority

W = get_hazard("flood").priority_weights


def test_max_inputs_score_one():
    pb = compute_priority(5, 50, 5, 500, True, W)
    assert pb.score == pytest.approx(1.0)


def test_min_inputs_score_zero():
    pb = compute_priority(1, 0, 0, 0, False, W)
    assert pb.score == 0.0


def test_weights_match_brief():
    # 0.35 sev + 0.25 people + 0.20 vuln + 0.10 wait + 0.10 sat
    pb = compute_priority(5, 0, 0, 0, False, W)
    assert pb.score == pytest.approx(0.35)
    pb = compute_priority(1, 0, 0, 0, True, W)
    assert pb.score == pytest.approx(0.10)
    pb = compute_priority(1, 10, 0, 0, False, W)
    assert pb.score == pytest.approx(0.25)


def test_terms_normalised_and_capped():
    pb = compute_priority(3, 5, 1, 60, False, W)
    # sev (3-1)/4=0.5 -> .175 ; people 5/10 -> .125 ; vuln 1/3 -> .0667 ; wait 60/120 -> .05
    assert pb.score == pytest.approx(0.175 + 0.125 + 0.2 / 3 + 0.05, abs=1e-3)
    capped = compute_priority(3, 500, 1, 60, False, W)
    assert capped.people == pytest.approx(0.25)


def test_monotonic_in_severity():
    scores = [compute_priority(s, 3, 1, 10, True, W).score for s in range(1, 6)]
    assert scores == sorted(scores)
    assert len(set(scores)) == 5
