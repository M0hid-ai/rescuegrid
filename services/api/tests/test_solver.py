from app.solver.dispatch import SolverIncident, SolverTeam, solve_dispatch
from app.solver.matrix import Place, build_matrix

TEAMS = [
    SolverTeam("boat-1", 31.072, 74.455, 8, ["boat", "water_rescue", "first_aid"]),
    SolverTeam("med-1", 31.118, 74.452, 4, ["medical", "first_aid"]),
    SolverTeam("rescue-1", 31.112, 74.438, 6, ["heavy_rescue", "first_aid"]),
]


def incidents():
    return [
        SolverIncident("i-roof", 31.027, 74.431, 5, 0.90, ["boat"], inside_extent=True),  # boat-only
        SolverIncident("i-road-a", 31.095, 74.385, 2, 0.60),
        SolverIncident("i-road-b", 31.130, 74.500, 3, 0.50),
        SolverIncident("i-med", 31.100, 74.470, 1, 0.70, ["medical"]),
        SolverIncident("i-road-c", 31.140, 74.420, 2, 0.30),
    ]


def solve(incs=None, teams=None):
    return solve_dispatch(incs or incidents(), teams or TEAMS, {"road": 30, "boat": 12}, time_limit_s=0.5, use_routes_api=False)


def team_of(sol, inc_id):
    for r in sol.routes:
        if inc_id in [s.incident_id for s in r.stops]:
            return r.team_id
    return None


def test_all_served_when_feasible():
    sol = solve()
    assert sol.status == "ok"
    assert sol.unassigned == []


def test_boat_only_incident_goes_to_boat():
    sol = solve()
    assert team_of(sol, "i-roof") == "boat-1"
    stop = next(s for r in sol.routes for s in r.stops if s.incident_id == "i-roof")
    assert stop.travel_mode == "boat"


def test_skill_constraint_medical():
    assert team_of(solve(), "i-med") == "med-1"


def test_capacity_respected():
    sol = solve()
    caps = {t.id: t.capacity for t in TEAMS}
    for r in sol.routes:
        assert r.load <= caps[r.team_id]


def test_capacity_overflow_drops_lowest_priority():
    incs = [
        SolverIncident("big-hi", 31.10, 74.40, 6, 0.9),
        SolverIncident("big-lo", 31.10, 74.41, 6, 0.1),
    ]
    teams = [SolverTeam("t", 31.11, 74.44, 6, [])]
    sol = solve(incs, teams)
    assert team_of(sol, "big-hi") == "t"
    assert sol.unassigned == ["big-lo"]


def test_no_eligible_team_left_unassigned():
    incs = [SolverIncident("needs-heli", 31.0, 74.4, 1, 0.9, ["air"])]
    sol = solve(incs)
    assert sol.unassigned == ["needs-heli"]


def test_etas_increase_along_route():
    sol = solve()
    for r in sol.routes:
        etas = [s.eta_min for s in r.stops]
        assert etas == sorted(etas)


def test_matrix_boat_leg_slower_than_road():
    a = Place("a", 31.10, 74.40, False)
    b = Place("b", 31.05, 74.40, False)
    b_in = Place("b", 31.05, 74.40, True)
    road = build_matrix([a, b], {"road": 30, "boat": 12}, use_routes_api=False)
    boat = build_matrix([a, b_in], {"road": 30, "boat": 12}, use_routes_api=False)
    assert road.modes[0][1] == "road" and boat.modes[0][1] == "boat"
    assert boat.minutes[0][1] > road.minutes[0][1] * 2
