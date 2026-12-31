from datetime import time

from src.core.models import (
    Day,
    RoomType,
    Session,
    SessionType,
    TimeSlot,
)


def is_available(resource, day, time_slot):
    """Check that the resource is available for the whole time slot."""
    return any(
        availability.day == day
        and availability.time_slot.start_time <= time_slot.start_time
        and availability.time_slot.end_time >= time_slot.end_time
        for availability in resource.availability
    )


def create_time_slots(duration_hours):
    """Create hourly aligned time slots between 08:30 and 17:30."""
    if duration_hours not in (2, 3):
        raise ValueError("Session duration must be 2 or 3 hours")

    work_start = 8 * 60 + 30
    work_end = 17 * 60 + 30
    duration_minutes = duration_hours * 60

    slots = []
    start_minutes = work_start

    while start_minutes + duration_minutes <= work_end:
        end_minutes = start_minutes + duration_minutes
        start = time(start_minutes // 60, start_minutes % 60)
        end = time(end_minutes // 60, end_minutes % 60)
        slots.append(TimeSlot(start, end))
        start_minutes += 60

    return slots


def create_options_for_session(
    course,
    instructors,
    rooms,
    session_type,
    duration_hours,
    lab_group=None,
):
    """Build all resource/day/time combinations for one required session."""
    room_type = (
        RoomType.LECTURE_HALL
        if session_type == SessionType.LECTURE
        else RoomType.LAB
    )

    suitable_rooms = [room for room in rooms if room.room_type == room_type]
    time_slots = create_time_slots(duration_hours)
    options = []

    for instructor in instructors:
        for room in suitable_rooms:
            for day in Day:
                for time_slot in time_slots:
                    if not is_available(instructor, day, time_slot):
                        continue
                    if not is_available(room, day, time_slot):
                        continue

                    options.append(
                        Session(
                            course=course,
                            instructor=instructor,
                            room=room,
                            day=day,
                            time_slot=time_slot,
                            session_type=session_type,
                            lab_group=lab_group,
                        )
                    )

    return options


def generate_session_options(courses, instructors_by_course, rooms, durations_by_course):
    """Generate candidate options for one lecture and each lab group per course.

    instructors_by_course example:
        {"AI101": [instructor_1, instructor_2]}

    durations_by_course example:
        {"AI101": {"lecture": 2, "lab": 3}}
    """
    session_options = []

    for course in courses:
        if course.course_id not in instructors_by_course:
            raise ValueError(
                f"No instructors were assigned to course {course.course_id}"
            )
        if course.course_id not in durations_by_course:
            raise ValueError(
                f"No session durations were provided for course {course.course_id}"
            )

        instructors = instructors_by_course[course.course_id]
        durations = durations_by_course[course.course_id]

        if not instructors:
            raise ValueError(
                f"Course {course.course_id} must have at least one instructor"
            )

        lecture_options = create_options_for_session(
            course=course,
            instructors=instructors,
            rooms=rooms,
            session_type=SessionType.LECTURE,
            duration_hours=durations["lecture"],
        )
        session_options.append(lecture_options)

        for lab_group in course.lab_groups:
            lab_options = create_options_for_session(
                course=course,
                instructors=instructors,
                rooms=rooms,
                session_type=SessionType.LAB,
                duration_hours=durations["lab"],
                lab_group=lab_group,
            )
            session_options.append(lab_options)

    return session_options
