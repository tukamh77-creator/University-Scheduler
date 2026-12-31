from datetime import datetime, time, timedelta

from src.core.models import Day, Room, RoomType, Session, SessionType, TimeSlot
from src.core.session_requirement import SessionRequirement

SESSION_DURATION = timedelta(hours=2)
WORK_START = time(8, 30)
WORK_END = time(17, 30)
SLOT_INTERVAL = timedelta(hours=1)


def generate_time_slots() -> list[TimeSlot]:
    """Generate 2-hour slots, starting hourly, within 08:30–17:30."""
    anchor = datetime(2000, 1, 1, WORK_START.hour, WORK_START.minute)
    end_of_day = datetime(2000, 1, 1, WORK_END.hour, WORK_END.minute)
    slots: list[TimeSlot] = []
    current = anchor
    while current + SESSION_DURATION <= end_of_day:
        end = current + SESSION_DURATION
        slots.append(TimeSlot(current.time(), end.time()))
        current += SLOT_INTERVAL
    return slots


def _covers(availability, day: Day, slot: TimeSlot) -> bool:
    return any(
        item.day == day
        and item.time_slot.start_time <= slot.start_time
        and item.time_slot.end_time >= slot.end_time
        for item in availability
    )


def generate_candidates(requirement: SessionRequirement, rooms: list[Room]) -> list[Session]:
    room_type = (
        RoomType.LECTURE_HALL
        if requirement.session_type == SessionType.LECTURE
        else RoomType.LAB
    )
    suitable_rooms = [room for room in rooms if room.room_type == room_type]
    candidates: list[Session] = []
    for day in Day:
        for slot in generate_time_slots():
            if not _covers(requirement.instructor.availability, day, slot):
                continue
            for room in suitable_rooms:
                if _covers(room.availability, day, slot):
                    candidates.append(Session(
                        course=requirement.course,
                        instructor=requirement.instructor,
                        room=room,
                        day=day,
                        time_slot=slot,
                        session_type=requirement.session_type,
                        lab_group=requirement.lab_group,
                    ))
    return candidates


def generate_all_candidates(requirements: list[SessionRequirement], rooms: list[Room]) -> dict[SessionRequirement, list[Session]]:
    return {requirement: generate_candidates(requirement, rooms) for requirement in requirements}
