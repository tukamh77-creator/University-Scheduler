import json
from pathlib import Path
from datetime import time

from src.core.models import (
    Specialization,
    RoomType,
    Day,
    StudentGroup,
    LabGroup,
    Course,
    Instructor,
    Room,
    TimeSlot,
    Availability,
    InstructorPreference
)

def load_json(file_path: str) -> dict :
    path = Path(file_path)

    with path.open("r",encoding="utf-8") as file:
        return json.load(file)

def create_student_group(data: dict) -> StudentGroup:
    return StudentGroup(
        group_id=data["group_id"],
        specialization = Specialization(data["specialization"]),
        year = data["year"]
    )

def create_lab_group(data: dict, student_group: StudentGroup) -> LabGroup:
    return LabGroup(
        group_id=data["group_id"],
        student_group=student_group
    )

def create_time_slot(data: dict) -> TimeSlot:
    return TimeSlot(
        start_time=time.fromisoformat(data["start_time"]),
        end_time=time.fromisoformat(data["end_time"])
    )

def create_availability(data: dict) -> Availability:
    return Availability(
        day=Day(data["day"]),
        time_slot=create_time_slot(data["time_slot"])
    )

def create_instructor_preference(data: dict) -> InstructorPreference:
    return InstructorPreference(
        day=Day(data["day"]),
        time_slot=create_time_slot(data["time_slot"])
    )

def create_course(
    data: dict,
    student_group: StudentGroup,
    lab_groups: tuple[LabGroup, ...]
) -> Course:
    return Course(
        course_id=data["course_id"],
        name=data["name"],
        student_group=student_group,
        lab_groups=lab_groups
    )

def create_instructor(data: dict) -> Instructor:
    availability = tuple(
        create_availability(item)
        for item in data["availability"]
    )

    preferences = tuple(
        create_instructor_preference(item)
        for item in data.get("preferences", [])
    )

    return Instructor(
        instructor_id=data["instructor_id"],
        name=data["name"],
        availability=availability,
        preferences=preferences
    )

def create_room(data: dict) -> Room:
    availability = tuple(
        create_availability(item)
        for item in data["availability"]
    )

    return Room(
        room_id=data["room_id"],
        name=data["name"],
        room_type=RoomType(data["room_type"]),
        availability=availability
    )

def load_data(file_path: str) -> dict:
    data = load_json(file_path)

    # 1. Create student groups
    student_groups = [
        create_student_group(item)
        for item in data["student_groups"]
    ]

    student_groups_by_id = {
        group.group_id: group
        for group in student_groups
    }

    # 2. Create lab groups and link them to student groups
    lab_groups = []

    for item in data["lab_groups"]:
        student_group_id = item["student_group_id"]

        if student_group_id not in student_groups_by_id:
            raise ValueError(
                f"Unknown student group ID: {student_group_id}"
            )

        student_group = student_groups_by_id[student_group_id]

        lab_group = create_lab_group(item, student_group)
        lab_groups.append(lab_group)

    lab_groups_by_id = {
        group.group_id: group
        for group in lab_groups
    }

    # 3. Create courses and link them to their groups
    courses = []

    for item in data["courses"]:
        student_group_id = item["student_group_id"]

        if student_group_id not in student_groups_by_id:
            raise ValueError(
                f"Unknown student group ID: {student_group_id}"
            )

        student_group = student_groups_by_id[student_group_id]

        course_lab_groups = []

        for lab_group_id in item["lab_group_ids"]:
            if lab_group_id not in lab_groups_by_id:
                raise ValueError(
                    f"Unknown lab group ID: {lab_group_id}"
                )

            course_lab_groups.append(
                lab_groups_by_id[lab_group_id]
            )

        course = create_course(
            item,
            student_group,
            tuple(course_lab_groups)
        )

        courses.append(course)

    # 4. Create instructors and rooms
    instructors = [
        create_instructor(item)
        for item in data["instructors"]
    ]

    rooms = [
        create_room(item)
        for item in data["rooms"]
    ]

    return {
        "student_groups": student_groups,
        "lab_groups": lab_groups,
        "courses": courses,
        "instructors": instructors,
        "rooms": rooms
    }
