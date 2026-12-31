import heapq
from dataclasses import dataclass
from datetime import time
from enum import Enum
from itertools import count
from time import perf_counter

from src.core.models import (
    Course,
    Day,
    Instructor,
    Room,
    RoomType,
    ScheduleState,
    Session,
    SessionType,
    TimeSlot,
)

from src.core.hard_constraints import is_valid_session

from src.evaluation.cost_function import (
    DEFAULT_COST_CONFIG,
    CostConfig,
    SessionRequirement,
    calculate_transition_cost,
)

WORK_START_MINUTES = 8 * 60 + 30
WORK_END_MINUTES = 17 * 60 + 30
PERIOD_MINUTES = 60

SESSION_DURATIONS = (120, 180)

ROOM_TYPE_BY_SESSION_TYPE = {
    SessionType.LECTURE: RoomType.LECTURE_HALL,
    SessionType.LAB: RoomType.LAB,
}


class SearchStatus(Enum):
    SOLVED = "solved"
    NO_SOLUTION = "no_solution"
    LIMIT_REACHED = "limit_reached"


@dataclass(frozen=True)
class SearchMetrics:
    elapsed_seconds: float
    visited_states: int
    expanded_states: int
    generated_states: int
    max_frontier_size: int


@dataclass(frozen=True)
class SearchResult:
    status: SearchStatus
    schedule: ScheduleState | None
    total_cost: float | None
    metrics: SearchMetrics


def build_session_requirements(
    courses: list[Course]
) -> list[SessionRequirement]:
    requirements = []

    for course in courses:
        requirements.append(
            SessionRequirement(course, SessionType.LECTURE)
        )

        for lab_group in course.lab_groups:
            requirements.append(
                SessionRequirement(course, SessionType.LAB, lab_group)
            )

    return requirements


def build_time_slots(
    durations: tuple[int, ...] = SESSION_DURATIONS
) -> list[TimeSlot]:
    return [
        TimeSlot(
            start_time=time(*divmod(start, 60)),
            end_time=time(*divmod(start + duration, 60))
        )
        for duration in durations
        for start in range(
            WORK_START_MINUTES,
            WORK_END_MINUTES - duration + 1,
            PERIOD_MINUTES
        )
    ]


def build_candidate_sessions(
    requirement: SessionRequirement,
    instructors: list[Instructor],
    rooms: list[Room],
    durations: tuple[int, ...] = SESSION_DURATIONS
) -> list[Session]:
    room_type = ROOM_TYPE_BY_SESSION_TYPE[requirement.session_type]
    empty_schedule = ScheduleState(sessions=[])

    candidates = (
        Session(
            course=requirement.course,
            instructor=instructor,
            room=room,
            day=day,
            time_slot=time_slot,
            session_type=requirement.session_type,
            lab_group=requirement.lab_group
        )
        for day in Day
        for time_slot in build_time_slots(durations)
        for instructor in instructors
        for room in rooms
        if room.room_type == room_type
    )

    return [
        session
        for session in candidates
        if is_valid_session(session, empty_schedule)
    ]


def uniform_cost_search(
    data: dict,
    config: CostConfig = DEFAULT_COST_CONFIG,
    durations: tuple[int, ...] = SESSION_DURATIONS,
    max_expanded_states: int | None = None
) -> SearchResult:
    start_time = perf_counter()

    steps = sorted(
        (
            (
                requirement,
                build_candidate_sessions(
                    requirement,
                    data["instructors"],
                    data["rooms"],
                    durations
                )
            )
            for requirement in build_session_requirements(data["courses"])
        ),
        key=lambda step: len(step[1])
    )
    requirements = tuple(requirement for requirement, _ in steps)

    insertion_order = count()
    frontier = [(0, 0, next(insertion_order), ())]

    status = SearchStatus.NO_SOLUTION
    schedule = None
    total_cost = None
    visited_states = 0
    expanded_states = 0
    generated_states = 0
    max_frontier_size = 1

    while frontier:
        if (
            max_expanded_states is not None
            and expanded_states >= max_expanded_states
            and len(frontier[0][3]) < len(steps)
        ):
            status = SearchStatus.LIMIT_REACHED
            break

        path_cost, _, _, sessions = heapq.heappop(frontier)
        visited_states += 1

        if len(sessions) == len(steps):
            status = SearchStatus.SOLVED
            schedule = ScheduleState(sessions=list(sessions))
            total_cost = path_cost
            break

        expanded_states += 1
        current_schedule = ScheduleState(sessions=list(sessions))
        _, candidates = steps[len(sessions)]
        remaining = requirements[len(sessions) + 1:]

        for session in candidates:
            if not is_valid_session(session, current_schedule):
                continue

            step_cost = calculate_transition_cost(
                current_schedule,
                session,
                remaining,
                config
            )

            heapq.heappush(
                frontier,
                (
                    path_cost + step_cost,
                    -(len(sessions) + 1),
                    next(insertion_order),
                    (*sessions, session)
                )
            )
            generated_states += 1

        max_frontier_size = max(max_frontier_size, len(frontier))

    return SearchResult(
        status=status,
        schedule=schedule,
        total_cost=total_cost,
        metrics=SearchMetrics(
            elapsed_seconds=perf_counter() - start_time,
            visited_states=visited_states,
            expanded_states=expanded_states,
            generated_states=generated_states,
            max_frontier_size=max_frontier_size
        )
    )