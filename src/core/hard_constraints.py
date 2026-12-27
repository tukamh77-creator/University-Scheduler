from datetime import time

from src.core.models import (
    Session,
    ScheduleState,
    SessionType,
  )

def has_student_group_conflict(
        session: Session,
        schedule: ScheduleState
) -> bool:
    for existing_session in schedule.sessions:
        if (
            existing_session.course.student_group
                == session.course.student_group
            and (
                existing_session.session_type == SessionType.LECTURE
                or session.session_type == SessionType.LECTURE
            )
            and existing_session.day == session.day
            and existing_session.time_slot.start_time
                < session.time_slot.end_time
            and session.time_slot.start_time
                < existing_session.time_slot.end_time
        ):
            return True

    return False

def has_lab_group_conflict(
    session: Session,
    schedule: ScheduleState
) -> bool:

    if session.session_type != SessionType.LAB:
        return False

    for existing_session in schedule.sessions:

        if (
            existing_session.session_type == SessionType.LAB
            and existing_session.lab_group == session.lab_group
            and existing_session.day == session.day
            and existing_session.time_slot.start_time
                < session.time_slot.end_time
            and session.time_slot.start_time
                < existing_session.time_slot.end_time
        ):
            return True

    return False

def has_instructor_conflict(
    session: Session,
    schedule: ScheduleState
) -> bool:

    for existing_session in schedule.sessions:

        if (
            existing_session.instructor == session.instructor
            and existing_session.day == session.day
            and existing_session.time_slot.start_time
                < session.time_slot.end_time
            and session.time_slot.start_time
                < existing_session.time_slot.end_time
        ):
            return True

    return False

def has_room_conflict(
    session: Session,
    schedule: ScheduleState
) -> bool:

    for existing_session in schedule.sessions:

        if (
            existing_session.room == session.room
            and existing_session.day == session.day
            and existing_session.time_slot.start_time
                < session.time_slot.end_time
            and session.time_slot.start_time
                < existing_session.time_slot.end_time
        ):
            return True

    return False

def is_instructor_available(session: Session) -> bool:

    return any(
        availability.day == session.day
        and availability.time_slot.start_time
            <= session.time_slot.start_time
        and availability.time_slot.end_time
            >= session.time_slot.end_time
        for availability in session.instructor.availability
    )

def is_room_available(session: Session) -> bool:

    return any(
        availability.day == session.day
        and availability.time_slot.start_time
            <= session.time_slot.start_time
        and availability.time_slot.end_time
            >= session.time_slot.end_time
        for availability in session.room.availability
    )

def is_within_working_hours(session: Session) -> bool:
    work_start = time(8, 30)
    work_end = time(17, 30)

    if (
        session.time_slot.start_time < work_start
        or session.time_slot.end_time > work_end
    ):
        return False

    return True

def is_valid_session(
        session: Session,
        schedule: ScheduleState
) -> bool:

    if not is_within_working_hours(session):
        return False

    if has_student_group_conflict(session, schedule):
        return False

    if has_lab_group_conflict(session, schedule):
        return False

    if has_instructor_conflict(session, schedule):
        return False

    if has_room_conflict(session, schedule):
        return False
    
    if not is_instructor_available(session):
        return False

    if not is_room_available(session):
        return False
    return True