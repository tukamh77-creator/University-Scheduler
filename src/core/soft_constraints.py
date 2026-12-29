from datetime import time
from src.core.models import (
    Session,
    ScheduleState,
    SessionType,
    Day,
    LabGroup,
    Instructor,
    Course
)

def _get_total_gap_minutes(sessions: list[Session]) -> int:

    daily_sessions = {}

    for session in sessions:
        daily_sessions.setdefault(session.day, []).append(
            session.time_slot
        )

    total_gap_minutes = 0

    for time_slots in daily_sessions.values():

        time_slots.sort(key=lambda slot: slot.start_time)

        for i in range(len(time_slots) - 1):

            current_end = (
                time_slots[i].end_time.hour * 60
                + time_slots[i].end_time.minute
            )

            next_start = (
                time_slots[i + 1].start_time.hour * 60
                + time_slots[i + 1].start_time.minute
            )

            gap = next_start - current_end

            if gap > 0:
                total_gap_minutes += gap

    return total_gap_minutes

def matches_instructor_preference(session: Session) -> bool:

    if not session.instructor.preferences:
        return True

    return any(
        preference.day == session.day
        and preference.time_slot.start_time <= session.time_slot.start_time
        and preference.time_slot.end_time >= session.time_slot.end_time
        for preference in session.instructor.preferences
    )

def uses_same_room_for_consecutive_sessions(
    session: Session,
    schedule: ScheduleState
) -> bool:

    for existing_session in schedule.sessions:

        if (
            existing_session.instructor == session.instructor
            and existing_session.day == session.day
            and (
                existing_session.time_slot.end_time
                    == session.time_slot.start_time
                or existing_session.time_slot.start_time
                    == session.time_slot.end_time
            )
            and existing_session.room != session.room
        ):
            return False

    return True

def _get_lab_group_sessions(
    lab_group: LabGroup,
    schedule: ScheduleState
) -> list[Session]:

    return [
        session
        for session in schedule.sessions
        if (
            session.course.student_group == lab_group.student_group
            and (
                session.session_type == SessionType.LECTURE
                or (
                    session.session_type == SessionType.LAB
                    and session.lab_group == lab_group
                )
            )
        )
    ]

def has_student_schedule_gaps(
    lab_group: LabGroup,
    schedule: ScheduleState
) -> bool:

    return get_student_schedule_gap_minutes(
        lab_group,
        schedule
    ) > 0

def get_student_schedule_gap_minutes(
    lab_group: LabGroup,
    schedule: ScheduleState
) -> int:

    sessions = _get_lab_group_sessions(
        lab_group,
        schedule
    )

    return _get_total_gap_minutes(sessions)

def has_instructor_schedule_gaps(
    instructor: Instructor,
    schedule: ScheduleState
) -> bool:

    return get_instructor_schedule_gap_minutes(
        instructor,
        schedule
    ) > 0

def get_instructor_schedule_gap_minutes(
    instructor: Instructor,
    schedule: ScheduleState
) -> int:

    sessions = [
        session
        for session in schedule.sessions
        if session.instructor == instructor
    ]

    return _get_total_gap_minutes(sessions)

def has_instructor_sessions_across_multiple_days(
    instructor : Instructor,
    schedule: ScheduleState
) -> bool:

    instructor_days = {
        session.day
        for session in schedule.sessions
        if session.instructor == instructor
    }

    return len(instructor_days) > 1

def get_lab_group_working_days(
    lab_group: LabGroup,
    schedule: ScheduleState
) -> set[Day]:

    return {
        session.day
        for session in _get_lab_group_sessions(lab_group, schedule)
    }

def get_instructor_working_days(        
    instructor : Instructor,
    schedule: ScheduleState
) -> set[Day]:

    return {
        session.day
        for session in schedule.sessions
        if session.instructor == instructor
    }

def has_lab_sessions_across_multiple_days(
    course: Course,
    schedule: ScheduleState
) -> bool:
    lab_days = {
        session.day
        for session in schedule.sessions
        if (
            session.course == course
            and session.session_type == SessionType.LAB
        )
    }

    return len(lab_days) > 1

def has_lab_sessions_on_non_consecutive_days(
    course: Course,
    schedule: ScheduleState
) -> bool:

    lab_days = {
        session.day
        for session in schedule.sessions
        if (
            session.course == course
            and session.session_type == SessionType.LAB
        )
    }

    day_indices = sorted(
        list(Day).index(day)
        for day in lab_days
    )

    return any(
        day_indices[i + 1] - day_indices[i] > 1
        for i in range(len(day_indices) - 1)
    )

def get_lab_group_sessions_per_day(
    lab_group: LabGroup,
    schedule: ScheduleState
) -> dict[Day, int]:
    sessions_per_day = {}

    for session in _get_lab_group_sessions(lab_group, schedule):
        sessions_per_day[session.day] = (
            sessions_per_day.get(session.day, 0) + 1
        )

    return sessions_per_day

def get_instructor_sessions_per_day(
    instructor: Instructor,
    schedule: ScheduleState
) -> dict[Day, int]:

    sessions_per_day = {}

    for session in schedule.sessions:
        if session.instructor == instructor:
            sessions_per_day[session.day] = (
                sessions_per_day.get(session.day, 0) + 1
            )

    return sessions_per_day

def get_lab_group_latest_end_time(
    lab_group: LabGroup,
    schedule: ScheduleState,
    day: Day | None = None
) -> time | None:

    sessions = [
        session
        for session in _get_lab_group_sessions(lab_group, schedule)
        if day is None or session.day == day
    ]

    if not sessions:
        return None

    return max(
        session.time_slot.end_time
        for session in sessions
    )

def get_instructor_latest_end_time(
    instructor: Instructor,
    schedule: ScheduleState,
    day: Day | None = None
) -> time | None:

    instructor_sessions = [
        session
        for session in schedule.sessions
        if (
            session.instructor == instructor
            and (day is None or session.day == day)
        )
    ]

    if not instructor_sessions:
        return None

    return max(
        session.time_slot.end_time
        for session in instructor_sessions
    )