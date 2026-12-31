from collections.abc import Callable, Sequence
from math import inf

from src.core.hard_constraints import is_valid_session
from src.core.models import ScheduleState, Session
from src.core.session_requirement import SessionRequirement

CostFunction = Callable[[ScheduleState], float]
LowerBoundFunction = Callable[[ScheduleState], float]
ConstraintsChecker = Callable[[Session, ScheduleState], bool]


def order_requirements(
    requirements: Sequence[SessionRequirement],
    candidates: dict[SessionRequirement, list[Session]],
) -> list[SessionRequirement]:
    """Most-constrained-first: requirements with fewer candidates first."""
    return sorted(requirements, key=lambda req: len(candidates.get(req, [])))


def depth_first_branch_and_bound(
    requirements: Sequence[SessionRequirement],
    candidates: dict[SessionRequirement, list[Session]],
    cost_function: CostFunction,
    lower_bound_function: LowerBoundFunction,
    constraints_checker: ConstraintsChecker = is_valid_session,
    initial_solution: ScheduleState | Sequence[Session] | None = None,
) -> dict:
    """Find a minimum-cost complete schedule using DFS Branch and Bound.

    lower_bound_function(state) MUST return an admissible lower bound on the
    final total cost obtainable by completing state. The algorithm cannot
    guarantee optimality if this contract is not satisfied.
    Both cost_function and lower_bound_function receive ScheduleState.
    """
    ordered = order_requirements(requirements, candidates)
    for requirement in ordered:
        if not candidates.get(requirement):
            return {
                "best_solution": None, "best_cost": inf,
                "nodes_expanded": 0, "pruned_nodes": 1,
                "status": f"No candidates for {requirement.course.course_id}",
            }

    if initial_solution is None:
        best_solution = None
        upper_bound = inf
    else:
        initial_state = (
            initial_solution
            if isinstance(initial_solution, ScheduleState)
            else ScheduleState(list(initial_solution))
        )
        if len(initial_state.sessions) != len(ordered):
            raise ValueError("initial_solution must contain one session per requirement")
        best_solution = ScheduleState(initial_state.sessions.copy())
        upper_bound = float(cost_function(best_solution))

    nodes_expanded = 0
    pruned_nodes = 0
    state = ScheduleState([])

    def search(index: int) -> None:
        nonlocal best_solution, upper_bound, nodes_expanded, pruned_nodes
        nodes_expanded += 1

        if index == len(ordered):
            current_cost = float(cost_function(state))
            if current_cost < upper_bound:
                upper_bound = current_cost
                best_solution = ScheduleState(state.sessions.copy())
            return

        requirement = ordered[index]
        for candidate in candidates[requirement]:
            if not constraints_checker(candidate, state):
                pruned_nodes += 1
                continue

            state.sessions.append(candidate)
            lower_bound = float(lower_bound_function(state))
            if lower_bound >= upper_bound:
                pruned_nodes += 1
            else:
                search(index + 1)
            state.sessions.pop()

    search(0)
    return {
        "best_solution": best_solution,
        "best_cost": upper_bound,
        "nodes_expanded": nodes_expanded,
        "pruned_nodes": pruned_nodes,
        "status": "solution_found" if best_solution is not None else "no_solution",
    }
