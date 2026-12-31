from src.core.models import Course, Instructor, SessionType
from src.core.session_requirement import SessionRequirement


def generate_session_requirements(
    courses: list[Course],
    lecture_instructors: dict[str, Instructor],
    lab_instructors: dict[tuple[str, str], Instructor],
) -> list[SessionRequirement]:
    """Create one lecture requirement per course and one lab per LabGroup.

    Keys: lecture_instructors[course_id],
    lab_instructors[(course_id, lab_group_id)].
    Instructor category (doctor/professor) is selected by the input/UI layer;
    this project snapshot has no instructor-role field in its data model.
    """
    requirements: list[SessionRequirement] = []
    for course in courses:
        lecture_teacher = lecture_instructors.get(course.course_id)
        if lecture_teacher is None:
            raise ValueError(f"Missing lecture instructor for {course.course_id}")
        requirements.append(SessionRequirement(
            course=course,
            instructor=lecture_teacher,
            session_type=SessionType.LECTURE,
        ))
        for lab_group in course.lab_groups:
            key = (course.course_id, lab_group.group_id)
            lab_teacher = lab_instructors.get(key)
            if lab_teacher is None:
                raise ValueError(f"Missing lab instructor for {course.course_id}/{lab_group.group_id}")
            requirements.append(SessionRequirement(
                course=course,
                instructor=lab_teacher,
                session_type=SessionType.LAB,
                lab_group=lab_group,
            ))
    return requirements
