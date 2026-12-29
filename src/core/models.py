from dataclasses import dataclass
from enum import Enum
from datetime import time

class Specialization(Enum):
    AI = "AI"
    SE = "SE"
    NE = "NE"

class RoomType(Enum):
    LECTURE_HALL = "lecture_hall"
    LAB = "lab"

class Day(Enum):
    SUNDAY = "Sunday"
    MONDAY = "Monday"
    TUESDAY = "Tuesday"
    WEDNESDAY = "Wednesday"
    THURSDAY = "Thursday"

class SessionType(Enum):
    LECTURE = "lecture"
    LAB = "lab"

@dataclass(frozen=True)
class StudentGroup:
    group_id : str
    specialization : Specialization
    year : int 

    def __post_init__(self):
        if self.year not in (4,5):
            raise ValueError("Study year must be 4 or 5")

@dataclass(frozen=True)
class LabGroup:
    group_id : str
    student_group : StudentGroup

@dataclass(frozen=True)
class Course:
    course_id : str
    name : str
    student_group : StudentGroup
    lab_groups : tuple[LabGroup,...]

    def __post_init__(self): 
        for lab_group in self.lab_groups:
            if lab_group.student_group != self.student_group:
                raise ValueError("Lab group must belong to the course's student group")

@dataclass(frozen=True)
class Instructor:
    instructor_id: str
    name: str
    availability: tuple["Availability", ...]
    preferences: tuple["InstructorPreference", ...] = ()
    
@dataclass(frozen=True)
class Room :
    room_id : str
    name : str
    room_type : RoomType
    availability : tuple["Availability", ...]

@dataclass(frozen=True)
class TimeSlot:
    start_time: time
    end_time: time

    def __post_init__(self):
        if self.end_time <= self.start_time:
            raise ValueError("End hour must be after start hour")

@dataclass(frozen=True)
class Availability:
    day : Day
    time_slot : TimeSlot

@dataclass(frozen=True)
class InstructorPreference:
    day: Day
    time_slot: TimeSlot

@dataclass(frozen=True)
class Session:
    course : Course
    instructor : Instructor
    room : Room
    day : Day
    time_slot : TimeSlot
    session_type : SessionType
    lab_group : LabGroup | None = None

    def __post_init__(self):

        if not isinstance(self.day, Day):
            raise ValueError("Invalid working day")

        if not isinstance(self.session_type, SessionType):
            raise ValueError("Invalid session type")

        if self.session_type == SessionType.LECTURE:

            if self.room.room_type != RoomType.LECTURE_HALL:
                raise ValueError("Lecture must be assigned to a lecture hall")

            if self.lab_group is not None:
                raise ValueError("Lecture cannot be assigned to a lab group")

            
        elif self.session_type == SessionType.LAB:

            if self.room.room_type != RoomType.LAB:
                raise ValueError("Lab session must be assigned to a lab room")

            if self.lab_group is None:
                raise ValueError("Lab session must be assigned to a lab group")

            if self.lab_group not in self.course.lab_groups:
                raise ValueError("Lab group does not belong to this course")

        work_start_minutes = 8 * 60 + 30

        for boundary in (
            self.time_slot.start_time,
            self.time_slot.end_time
        ):
            boundary_minutes = (
                boundary.hour * 60
                + boundary.minute
            )

            if (
                boundary.second != 0
                or boundary.microsecond != 0
                or (boundary_minutes - work_start_minutes) % 60 != 0
            ):
                raise ValueError(
                    "Session times must align with one-hour periods "
                    "starting at 08:30"
                )
            
        duration = (
            self.time_slot.end_time.hour * 60
            + self.time_slot.end_time.minute
            - self.time_slot.start_time.hour * 60
            - self.time_slot.start_time.minute
        )

        if duration not in (120, 180):
            raise ValueError("Session duration must be 2 or 3 hours")

@dataclass
class ScheduleState:
    sessions : list[Session]