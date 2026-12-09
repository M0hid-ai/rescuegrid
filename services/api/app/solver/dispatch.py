"""OR-Tools dispatch solver. RescueGrid by InitialCommitSiri.

Vehicle routing (pywrapcp):
- vehicles = available teams, starting at their current locations, open-ended routes
- nodes = open incidents, demand = people (capped at the largest eligible boat/vehicle)
- capacity dimension, skill/access constraints via VehicleVar(index).SetValues(allowed + [-1])
- every incident is optional via AddDisjunction(penalty = int(priority * 100000))
- time dimension from the travel matrix; arrival time is softly penalised by priority
  so urgent incidents are visited first
- PATH_CHEAPEST_ARC + GUIDED_LOCAL_SEARCH, 2 s limit
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ortools.constraint_solver import pywrapcp, routing_enums_pb2

from app.solver.matrix import Place, TravelMatrix, build_matrix

SERVICE_MIN = 10  # minutes on scene per incident
HORIZON_MIN = 24 * 60
PENALTY_SCALE = 100_000
LATENESS_SCALE = 100  # per minute of arrival, multiplied by priority


@dataclass
class SolverTeam:
    id: str
    lat: float
    lng: float
    capacity: int
    skills: list[str]


@dataclass
class SolverIncident:
    id: str
    lat: float
    lng: float
    people: int
    priority: float
    required_skills: list[str] = field(default_factory=list)
    inside_extent: bool = False


@dataclass
class SolvedStop:
    incident_id: str
    eta_min: float
    travel_mode: str
    lat: float
    lng: float


@dataclass
class SolvedRoute:
    team_id: str
    stops: list[SolvedStop]
    path: list[dict]
    load: int


@dataclass
class DispatchSolution:
    routes: list[SolvedRoute]
    unassigned: list[str]
    objective: int | None
    status: str
    matrix_source: str


def eligible_teams(inc: SolverIncident, teams: list[SolverTeam]) -> list[int]:
    req = set(inc.required_skills)
    return [v for v, t in enumerate(teams) if req.issubset(set(t.skills))]


def solve_dispatch(
    incidents: list[SolverIncident],
    teams: list[SolverTeam],
    speeds_kmh: dict[str, float] | None = None,
    time_limit_s: float = 2.0,
    matrix: TravelMatrix | None = None,
    use_routes_api: bool = True,
) -> DispatchSolution:
    if not teams or not incidents:
        return DispatchSolution([], [i.id for i in incidents], 0, "empty", "none")

    V = len(teams)
    # node 0 = dummy end (free to reach), 1..V = team starts, V+1.. = incidents
    places = [Place("__end__", teams[0].lat, teams[0].lng)]
    places += [Place(f"team:{t.id}", t.lat, t.lng, False) for t in teams]
    places += [Place(f"inc:{i.id}", i.lat, i.lng, i.inside_extent) for i in incidents]
    if matrix is None:
        matrix = build_matrix(places[1:], speeds_kmh, use_routes_api=use_routes_api)
    # matrix covers places[1:]; shift by one
    def minutes(a: int, b: int) -> int:
        if a == 0 or b == 0:
            return 0
        return int(round(matrix.minutes[a - 1][b - 1]))

    def mode(a: int, b: int) -> str:
        if a == 0 or b == 0:
            return "road"
        return matrix.modes[a - 1][b - 1]

    n_nodes = len(places)
    starts = list(range(1, V + 1))
    ends = [0] * V
    manager = pywrapcp.RoutingIndexManager(n_nodes, V, starts, ends)
    routing = pywrapcp.RoutingModel(manager)

    def is_incident(node: int) -> bool:
        return node > V

    def transit(from_index: int, to_index: int) -> int:
        a = manager.IndexToNode(from_index)
        b = manager.IndexToNode(to_index)
        if b == 0:
            return 0
        service = SERVICE_MIN if is_incident(a) else 0
        return minutes(a, b) + service

    transit_idx = routing.RegisterTransitCallback(transit)
    routing.SetArcCostEvaluatorOfAllVehicles(transit_idx)
    routing.AddDimension(transit_idx, 0, HORIZON_MIN, True, "Time")
    time_dim = routing.GetDimensionOrDie("Time")

    max_cap = max(t.capacity for t in teams)
    demands = [0] * n_nodes
    for k, inc in enumerate(incidents):
        elig = eligible_teams(inc, teams)
        cap = max((teams[v].capacity for v in elig), default=max_cap)
        demands[V + 1 + k] = max(0, min(int(inc.people), cap))

    def demand(from_index: int) -> int:
        return demands[manager.IndexToNode(from_index)]

    demand_idx = routing.RegisterUnaryTransitCallback(demand)
    routing.AddDimensionWithVehicleCapacity(demand_idx, 0, [int(t.capacity) for t in teams], True, "Capacity")

    for k, inc in enumerate(incidents):
        node = V + 1 + k
        index = manager.NodeToIndex(node)
        allowed = eligible_teams(inc, teams)
        routing.VehicleVar(index).SetValues(allowed + [-1])
        routing.AddDisjunction([index], int(max(inc.priority, 0.0) * PENALTY_SCALE) + 1)
        time_dim.SetCumulVarSoftUpperBound(index, 0, max(1, int(inc.priority * LATENESS_SCALE)))

    params = pywrapcp.DefaultRoutingSearchParameters()
    params.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    params.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    params.time_limit.FromMilliseconds(int(time_limit_s * 1000))

    sol = routing.SolveWithParameters(params)
    if sol is None:
        return DispatchSolution([], [i.id for i in incidents], None, "no_solution", matrix.road_source)

    routes: list[SolvedRoute] = []
    served: set[str] = set()
    for v, team in enumerate(teams):
        index = routing.Start(v)
        stops: list[SolvedStop] = []
        path = [{"lat": team.lat, "lng": team.lng, "mode": "start"}]
        load = 0
        prev_node = manager.IndexToNode(index)
        index = sol.Value(routing.NextVar(index))
        while not routing.IsEnd(index):
            node = manager.IndexToNode(index)
            inc = incidents[node - V - 1]
            leg_mode = mode(prev_node, node)
            eta = sol.Min(time_dim.CumulVar(index))
            stops.append(SolvedStop(inc.id, float(eta), leg_mode, inc.lat, inc.lng))
            path.append({"lat": inc.lat, "lng": inc.lng, "mode": leg_mode})
            load += demands[node]
            served.add(inc.id)
            prev_node = node
            index = sol.Value(routing.NextVar(index))
        if stops:
            routes.append(SolvedRoute(team.id, stops, path, load))

    unassigned = [i.id for i in incidents if i.id not in served]
    return DispatchSolution(routes, unassigned, int(sol.ObjectiveValue()), "ok", matrix.road_source)
