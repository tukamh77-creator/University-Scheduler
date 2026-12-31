from dataclasses import dataclass, field, fields
from datetime import time
from math import isfinite

from src.core.models import (
    Course,
    Instructor,
    LabGroup,
    ScheduleState,
    Session,
    SessionType,
)

from src.core.soft_constraints import (
    get_instructor_latest_end_time,
    get_instructor_schedule_gap_minutes,
    get_instructor_sessions_per_day,
    get_instructor_working_days,
    get_lab_group_latest_end_time,
    get_lab_group_sessions_per_day,
    get_lab_group_working_days,
    get_student_schedule_gap_minutes,
    has_lab_sessions_across_multiple_days,
    has_lab_sessions_on_non_consecutive_days,
    matches_instructor_preference,
    uses_same_room_for_consecutive_sessions,
)

MAX_SESSION_MINUTES = 180


@dataclass(frozen=True)
class SessionRequirement:
    course: Course
    session_type: SessionType
    lab_group: LabGroup | None = None


@dataclass(frozen=True)
class CostWeights:
    instructor_preference: float = 4
    student_gap: float = 3
    instructor_gap: float = 2
    student_late: float = 2
    instructor_late: float = 1
    student_extra_day: float = 1
    instructor_extra_day: float = 1
    student_overload: float = 3
    instructor_overload: float = 2
    labs_on_multiple_days: float = 2
    labs_on_separated_days: float = 3
    room_change: float = 1

    def __post_init__(self):
        for weight in fields(self):
            value = getattr(self, weight.name)

            if not isfinite(value) or value < 0:
                raise ValueError(
                    f"Weight must be a non-negative number: {weight.name}"
                )


@dataclass(frozen=True)
class CostConfig:
    weights: CostWeights = field(default_factory=CostWeights)
    late_after: time = time(15, 30)
    max_sessions_per_day: int = 3


DEFAULT_COST_CONFIG = CostConfig()


def _to_minutes(value: time) -> int:
    return value.hour * 60 + value.minute


def _get_late_hours(latest_end: time, late_after: time) -> float:
    return max(0, _to_minutes(latest_end) - _to_minutes(late_after)) / 60


def _get_unavoidable_gap_hours(
    gap_minutes: int,
    remaining_sessions: int
) -> float:
    fillable_minutes = remaining_sessions * MAX_SESSION_MINUTES

    return max(0, gap_minutes - fillable_minutes) / 60


def _get_overload(sessions_per_day: dict, limit: int) -> int:
    return sum(
        max(0, count - limit)
        for count in sessions_per_day.values()
    )


def _get_student_views(courses: list[Course]) -> list[LabGroup]:
    views = list(dict.fromkeys(
        lab_group
        for course in courses
        for lab_group in course.lab_groups
    ))

    covered_groups = {view.student_group for view in views}

    for course in courses:
        if course.student_group not in covered_groups:
            covered_groups.add(course.student_group)
            views.append(
                LabGroup(
                    course.student_group.group_id,
                    course.student_group
                )
            )

    return views


def _count_remaining_for_students(
    view: LabGroup,
    remaining: tuple[SessionRequirement, ...]
) -> int:
    return sum(
        requirement.course.student_group == view.student_group
        and (
            requirement.session_type == SessionType.LECTURE
            or requirement.lab_group == view
        )
        for requirement in remaining
    )


def _count_room_changes(schedule: ScheduleState) -> int:
    room_changes = 0

    for session in schedule.sessions:
        earlier_sessions = ScheduleState(sessions=[
            other
            for other in schedule.sessions
            if (
                other.day == session.day
                and other.time_slot.end_time <= session.time_slot.start_time
            )
        ])

        if not uses_same_room_for_consecutive_sessions(
            session,
            earlier_sessions
        ):
            room_changes += 1

    return room_changes


def get_violations(
    schedule: ScheduleState,
    remaining: tuple[SessionRequirement, ...] = (),
    config: CostConfig = DEFAULT_COST_CONFIG
) -> dict[str, float]:
    violations = {weight.name: 0 for weight in fields(CostWeights)}

    courses = list(dict.fromkeys(
        [session.course for session in schedule.sessions]
        + [requirement.course for requirement in remaining]
    ))

    instructors: list[Instructor] = list(dict.fromkeys(
        session.instructor for session in schedule.sessions
    ))

    violations["instructor_preference"] = sum(
        not matches_instructor_preference(session)
        for session in schedule.sessions
    )

    violations["room_change"] = _count_room_changes(schedule)

    for view in _get_student_views(courses):
        working_days = get_lab_group_working_days(view, schedule)

        violations["student_gap"] += _get_unavoidable_gap_hours(
            get_student_schedule_gap_minutes(view, schedule),
            _count_remaining_for_students(view, remaining)
        )
        violations["student_late"] += sum(
            _get_late_hours(
                get_lab_group_latest_end_time(view, schedule, day),
                config.late_after
            )
            for day in working_days
        )
        violations["student_extra_day"] += max(0, len(working_days) - 1)
        violations["student_overload"] += _get_overload(
            get_lab_group_sessions_per_day(view, schedule),
            config.max_sessions_per_day
        )

    for instructor in instructors:
        working_days = get_instructor_working_days(instructor, schedule)

        violations["instructor_gap"] += _get_unavoidable_gap_hours(
            get_instructor_schedule_gap_minutes(instructor, schedule),
            len(remaining)
        )
        violations["instructor_late"] += sum(
            _get_late_hours(
                get_instructor_latest_end_time(instructor, schedule, day),
                config.late_after
            )
            for day in working_days
        )
        violations["instructor_extra_day"] += max(0, len(working_days) - 1)
        violations["instructor_overload"] += _get_overload(
            get_instructor_sessions_per_day(instructor, schedule),
            config.max_sessions_per_day
        )

    for course in courses:
        violations["labs_on_multiple_days"] += (
            has_lab_sessions_across_multiple_days(course, schedule)
        )

        has_remaining_labs = any(
            requirement.course == course
            and requirement.session_type == SessionType.LAB
            for requirement in remaining
        )

        violations["labs_on_separated_days"] += (
            not has_remaining_labs
            and has_lab_sessions_on_non_consecutive_days(course, schedule)
        )

    return violations


def get_cost_breakdown(
    schedule: ScheduleState,
    remaining: tuple[SessionRequirement, ...] = (),
    config: CostConfig = DEFAULT_COST_CONFIG
) -> dict[str, float]:
    return {
        name: getattr(config.weights, name) * amount
        for name, amount in get_violations(
            schedule,
            remaining,
            config
        ).items()
    }


def calculate_schedule_cost(
    schedule: ScheduleState,
    remaining: tuple[SessionRequirement, ...] = (),
    config: CostConfig = DEFAULT_COST_CONFIG
) -> float:
    return sum(get_cost_breakdown(schedule, remaining, config).values())


def calculate_transition_cost(
    schedule: ScheduleState,
    session: Session,
    remaining: tuple[SessionRequirement, ...] = (),
    config: CostConfig = DEFAULT_COST_CONFIG
) -> float:
    requirement = SessionRequirement(
        session.course,
        session.session_type,
        session.lab_group
    )

    cost_before = calculate_schedule_cost(
        schedule,
        (requirement, *remaining),
        config
    )
    cost_after = calculate_schedule_cost(
        ScheduleState(sessions=[*schedule.sessions, session]),
        remaining,
        config
    )

    return max(0, cost_after - cost_before)