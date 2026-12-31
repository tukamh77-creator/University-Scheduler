from dataclasses import dataclass
from typing import ClassVar

from src.core.models import Course, Instructor, LabGroup, SessionType


@dataclass(frozen=True)
class SessionRequirement:
    """A weekly session that has not yet been assigned a time or room."""

    course: Course
    instructor: Instructor
    session_type: SessionType
    lab_group: LabGroup | None = None

    DURATION_MINUTES: ClassVar[int] = 120

    def __post_init__(self) -> None:
        if not isinstance(self.session_type, SessionType):
            raise ValueError("Invalid session type")
        if self.session_type == SessionType.LECTURE:
            if self.lab_group is not None:
                raise ValueError("Lecture requirement cannot have a lab group")
        else:
            if self.lab_group is None:
                raise ValueError("Lab requirement must have a lab group")
            if self.lab_group not in self.course.lab_groups:
                raise ValueError("Lab group does not belong to this course")
