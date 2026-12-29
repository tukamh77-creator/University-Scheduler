# run command: python -m unittest tests.unit.test_soft_constraints -v

import unittest
from datetime import time

from src.core.models import (
    Specialization,
    RoomType,
    Day,
    SessionType,
    StudentGroup,
    LabGroup,
    Course,
    Instructor,
    InstructorPreference,
    Room,
    TimeSlot,
    Availability,
    Session,
    ScheduleState,
)

from src.core.soft_constraints import (
    matches_instructor_preference,
    uses_same_room_for_consecutive_sessions,
    has_student_schedule_gaps,
    has_instructor_schedule_gaps,
    has_instructor_sessions_across_multiple_days,
    get_lab_group_working_days,
    get_instructor_working_days,
    has_lab_sessions_across_multiple_days,
    has_lab_sessions_on_non_consecutive_days,
    get_lab_group_sessions_per_day,
    get_instructor_sessions_per_day,
    get_lab_group_latest_end_time,
    get_instructor_latest_end_time,
    get_student_schedule_gap_minutes,
    get_instructor_schedule_gap_minutes,
)


class TestSoftConstraints(unittest.TestCase):

    def setUp(self):
        self.student_group = StudentGroup(
            group_id="AI_4",
            specialization=Specialization.AI,
            year=4
        )

        self.lab_group_1 = LabGroup("G1", self.student_group)
        self.lab_group_2 = LabGroup("G2", self.student_group)

        self.availability = tuple(
            Availability(
                day=day,
                time_slot=TimeSlot(
                    time(8, 30),
                    time(17, 30)
                )
            )
            for day in Day
        )

        self.preferences = (
            InstructorPreference(
                day=Day.SUNDAY,
                time_slot=TimeSlot(
                    time(8, 30),
                    time(12, 30)
                )
            ),
        )

        self.instructor = Instructor(
            instructor_id="I1",
            name="Ahmad",
            availability=self.availability,
            preferences=self.preferences
        )

        self.instructor_without_preferences = Instructor(
            instructor_id="I2",
            name="Sara",
            availability=self.availability
        )

        self.lecture_room = Room(
            room_id="R1",
            name="Lecture Hall",
            room_type=RoomType.LECTURE_HALL,
            availability=self.availability
        )

        self.lab_room = Room(
            room_id="R2",
            name="Lab 1",
            room_type=RoomType.LAB,
            availability=self.availability
        )

        self.other_lab_room = Room(
            room_id="R3",
            name="Lab 2",
            room_type=RoomType.LAB,
            availability=self.availability
        )

        self.course = Course(
            course_id="AI101",
            name="Artificial Intelligence",
            student_group=self.student_group,
            lab_groups=(self.lab_group_1, self.lab_group_2)
        )

    def create_session(
        self,
        start="08:30",
        end="10:30",
        day=Day.SUNDAY,
        session_type=SessionType.LECTURE,
        lab_group=None,
        instructor=None,
        room=None,
        course=None
    ):
        if instructor is None:
            instructor = self.instructor

        if course is None:
            course = self.course

        if room is None:
            room = (
                self.lecture_room
                if session_type == SessionType.LECTURE
                else self.lab_room
            )

        return Session(
            course=course,
            instructor=instructor,
            room=room,
            day=day,
            time_slot=TimeSlot(
                time.fromisoformat(start),
                time.fromisoformat(end)
            ),
            session_type=session_type,
            lab_group=lab_group
        )

    def create_schedule(self, *sessions):
        return ScheduleState(sessions=list(sessions))

    # 1. Instructor preferences

    def test_matches_instructor_preference(self):
        session = self.create_session(
            start="09:30",
            end="11:30"
        )

        self.assertTrue(
            matches_instructor_preference(session)
        )

    def test_does_not_match_instructor_preference(self):
        session = self.create_session(
            start="13:30",
            end="15:30"
        )

        self.assertFalse(
            matches_instructor_preference(session)
        )

    def test_instructor_without_preferences(self):
        session = self.create_session(
            instructor=self.instructor_without_preferences
        )

        self.assertTrue(
            matches_instructor_preference(session)
        )

    # 2. Same room for consecutive sessions

    def test_consecutive_sessions_same_room(self):
        existing = self.create_session(
            start="08:30",
            end="10:30"
        )

        new_session = self.create_session(
            start="10:30",
            end="12:30"
        )

        schedule = self.create_schedule(existing)

        self.assertTrue(
            uses_same_room_for_consecutive_sessions(
                new_session,
                schedule
            )
        )

    def test_consecutive_sessions_different_rooms(self):
        existing = self.create_session(
            start="08:30",
            end="10:30",
            session_type=SessionType.LAB,
            lab_group=self.lab_group_1,
            room=self.lab_room
        )

        new_session = self.create_session(
            start="10:30",
            end="12:30",
            session_type=SessionType.LAB,
            lab_group=self.lab_group_2,
            room=self.other_lab_room
        )

        schedule = self.create_schedule(existing)

        self.assertFalse(
            uses_same_room_for_consecutive_sessions(
                new_session,
                schedule
            )
        )

    # 3. Student schedule gaps

    def test_student_schedule_has_gaps(self):
        first = self.create_session(
            start="08:30",
            end="10:30"
        )

        second = self.create_session(
            start="14:30",
            end="16:30",
            session_type=SessionType.LAB,
            lab_group=self.lab_group_1
        )

        schedule = self.create_schedule(first, second)

        self.assertTrue(
            has_student_schedule_gaps(
                self.lab_group_1,
                schedule
            )
        )

    def test_student_schedule_has_no_gaps(self):
        first = self.create_session(
            start="08:30",
            end="10:30"
        )

        second = self.create_session(
            start="10:30",
            end="12:30",
            session_type=SessionType.LAB,
            lab_group=self.lab_group_1
        )

        schedule = self.create_schedule(first, second)

        self.assertFalse(
            has_student_schedule_gaps(
                self.lab_group_1,
                schedule
            )
        )

    # 4. Instructor schedule gaps

    def test_instructor_schedule_has_gaps(self):
        first = self.create_session(
            start="08:30",
            end="10:30"
        )

        second = self.create_session(
            start="14:30",
            end="16:30"
        )

        schedule = self.create_schedule(first, second)

        self.assertTrue(
            has_instructor_schedule_gaps(
                self.instructor,
                schedule
            )
        )

    def test_instructor_schedule_has_no_gaps(self):
        first = self.create_session(
            start="08:30",
            end="10:30"
        )

        second = self.create_session(
            start="10:30",
            end="12:30"
        )

        schedule = self.create_schedule(first, second)

        self.assertFalse(
            has_instructor_schedule_gaps(
                self.instructor,
                schedule
            )
        )

    # 5. Instructor sessions across multiple days

    def test_instructor_sessions_across_multiple_days(self):
        first = self.create_session(
            day=Day.SUNDAY
        )

        second = self.create_session(
            day=Day.MONDAY
        )

        schedule = self.create_schedule(first, second)

        self.assertTrue(
            has_instructor_sessions_across_multiple_days(
                self.instructor,
                schedule
            )
        )

    def test_instructor_sessions_in_one_day(self):
        first = self.create_session(
            day=Day.SUNDAY
        )

        schedule = self.create_schedule(first)

        self.assertFalse(
            has_instructor_sessions_across_multiple_days(
                self.instructor,
                schedule
            )
        )

    # 6. Working days

    def test_get_lab_group_working_days(self):
        lecture = self.create_session(
            day=Day.SUNDAY
        )

        lab = self.create_session(
            day=Day.MONDAY,
            session_type=SessionType.LAB,
            lab_group=self.lab_group_1
        )

        other_group_lab = self.create_session(
            day=Day.WEDNESDAY,
            session_type=SessionType.LAB,
            lab_group=self.lab_group_2
        )

        schedule = self.create_schedule(
            lecture,
            lab,
            other_group_lab
        )

        result = get_lab_group_working_days(
            self.lab_group_1,
            schedule
        )

        self.assertEqual(
            result,
            {Day.SUNDAY, Day.MONDAY}
        )

    def test_get_instructor_working_days(self):
        first = self.create_session(
            day=Day.SUNDAY
        )

        second = self.create_session(
            day=Day.TUESDAY
        )

        schedule = self.create_schedule(first, second)

        result = get_instructor_working_days(
            self.instructor,
            schedule
        )

        self.assertEqual(
            result,
            {Day.SUNDAY, Day.TUESDAY}
        )

    # 7. Lab sessions across multiple days

    def test_lab_sessions_across_multiple_days(self):
        first = self.create_session(
            day=Day.SUNDAY,
            session_type=SessionType.LAB,
            lab_group=self.lab_group_1
        )

        second = self.create_session(
            day=Day.MONDAY,
            session_type=SessionType.LAB,
            lab_group=self.lab_group_2
        )

        schedule = self.create_schedule(first, second)

        self.assertTrue(
            has_lab_sessions_across_multiple_days(
                self.course,
                schedule
            )
        )

    def test_lab_sessions_in_one_day(self):
        first = self.create_session(
            day=Day.SUNDAY,
            session_type=SessionType.LAB,
            lab_group=self.lab_group_1
        )

        second = self.create_session(
            start="10:30",
            end="12:30",
            day=Day.SUNDAY,
            session_type=SessionType.LAB,
            lab_group=self.lab_group_2
        )

        schedule = self.create_schedule(first, second)

        self.assertFalse(
            has_lab_sessions_across_multiple_days(
                self.course,
                schedule
            )
        )

    def test_lab_sessions_on_non_consecutive_days(self):
        first = self.create_session(
            day=Day.SUNDAY,
            session_type=SessionType.LAB,
            lab_group=self.lab_group_1
        )

        second = self.create_session(
            day=Day.TUESDAY,
            session_type=SessionType.LAB,
            lab_group=self.lab_group_2
        )

        schedule = self.create_schedule(first, second)

        self.assertTrue(
            has_lab_sessions_on_non_consecutive_days(
                self.course,
                schedule
            )
        )

    def test_lab_sessions_on_consecutive_days(self):
        first = self.create_session(
            day=Day.MONDAY,
            session_type=SessionType.LAB,
            lab_group=self.lab_group_1
        )

        second = self.create_session(
            day=Day.TUESDAY,
            session_type=SessionType.LAB,
            lab_group=self.lab_group_2
        )

        schedule = self.create_schedule(first, second)

        self.assertFalse(
            has_lab_sessions_on_non_consecutive_days(
                self.course,
                schedule
            )
        )

    # 8. Sessions per day

    def test_get_lab_group_sessions_per_day(self):
        lecture = self.create_session(
            day=Day.SUNDAY
        )

        lab_1 = self.create_session(
            day=Day.SUNDAY,
            session_type=SessionType.LAB,
            lab_group=self.lab_group_1
        )

        lab_2 = self.create_session(
            day=Day.MONDAY,
            session_type=SessionType.LAB,
            lab_group=self.lab_group_1
        )

        other_group_lab = self.create_session(
            day=Day.WEDNESDAY,
            session_type=SessionType.LAB,
            lab_group=self.lab_group_2
        )

        schedule = self.create_schedule(
            lecture,
            lab_1,
            lab_2,
            other_group_lab
        )

        result = get_lab_group_sessions_per_day(
            self.lab_group_1,
            schedule
        )

        self.assertEqual(
            result,
            {
                Day.SUNDAY: 2,
                Day.MONDAY: 1
            }
        )

    def test_get_instructor_sessions_per_day(self):
        first = self.create_session(
            day=Day.SUNDAY
        )

        second = self.create_session(
            start="10:30",
            end="12:30",
            day=Day.SUNDAY
        )

        third = self.create_session(
            day=Day.MONDAY
        )

        schedule = self.create_schedule(first, second, third)

        result = get_instructor_sessions_per_day(
            self.instructor,
            schedule
        )

        self.assertEqual(
            result,
            {
                Day.SUNDAY: 2,
                Day.MONDAY: 1
            }
        )

    # 9. Latest ending time

    def test_get_lab_group_latest_end_time(self):
        first = self.create_session(
            start="08:30",
            end="10:30"
        )

        second = self.create_session(
            start="14:30",
            end="16:30",
            session_type=SessionType.LAB,
            lab_group=self.lab_group_1
        )

        schedule = self.create_schedule(first, second)

        result = get_lab_group_latest_end_time(
            self.lab_group_1,
            schedule
        )

        self.assertEqual(result, time(16, 30))

    def test_get_lab_group_latest_end_time_for_specific_day(self):
        sunday_session = self.create_session(
            start="08:30",
            end="10:30",
            day=Day.SUNDAY
        )

        monday_session = self.create_session(
            start="14:30",
            end="16:30",
            day=Day.MONDAY,
            session_type=SessionType.LAB,
            lab_group=self.lab_group_1
        )

        schedule = self.create_schedule(
            sunday_session,
            monday_session
        )

        result = get_lab_group_latest_end_time(
            self.lab_group_1,
            schedule,
            day=Day.SUNDAY
        )

        self.assertEqual(result, time(10, 30))

    def test_get_lab_group_latest_end_time_without_sessions(self):
        schedule = self.create_schedule()

        result = get_lab_group_latest_end_time(
            self.lab_group_1,
            schedule
        )

        self.assertIsNone(result)

    def test_get_instructor_latest_end_time(self):
        first = self.create_session(
            start="08:30",
            end="10:30"
        )

        second = self.create_session(
            start="14:30",
            end="16:30"
        )

        schedule = self.create_schedule(first, second)

        result = get_instructor_latest_end_time(
            self.instructor,
            schedule
        )

        self.assertEqual(result, time(16, 30))

    def test_get_instructor_latest_end_time_for_specific_day(self):
        sunday_session = self.create_session(
            start="08:30",
            end="10:30",
            day=Day.SUNDAY
        )

        monday_session = self.create_session(
            start="14:30",
            end="16:30",
            day=Day.MONDAY
        )

        schedule = self.create_schedule(
            sunday_session,
            monday_session
        )

        result = get_instructor_latest_end_time(
            self.instructor,
            schedule,
            day=Day.SUNDAY
        )

        self.assertEqual(result, time(10, 30))

    def test_get_instructor_latest_end_time_without_sessions(self):
        schedule = self.create_schedule()

        result = get_instructor_latest_end_time(
            self.instructor,
            schedule
        )

        self.assertIsNone(result)

    def test_get_student_schedule_gap_minutes(self):

        first = self.create_session(
            start="08:30",
            end="10:30"
        )

        second = self.create_session(
            start="14:30",
            end="16:30",
            session_type=SessionType.LAB,
            lab_group=self.lab_group_1
        )

        schedule = self.create_schedule(first, second)

        result = get_student_schedule_gap_minutes(
            self.lab_group_1,
            schedule
        )

        self.assertEqual(result, 240)

    def test_get_student_schedule_gap_minutes_without_gaps(self):

        first = self.create_session(
            start="08:30",
            end="10:30"
        )

        second = self.create_session(
            start="10:30",
            end="12:30",
            session_type=SessionType.LAB,
            lab_group=self.lab_group_1
        )

        schedule = self.create_schedule(first, second)

        result = get_student_schedule_gap_minutes(
            self.lab_group_1,
            schedule
        )

        self.assertEqual(result, 0)

    def test_get_instructor_schedule_gap_minutes(self):

        first = self.create_session(
            start="08:30",
            end="10:30"
        )

        second = self.create_session(
            start="14:30",
            end="16:30"
        )

        schedule = self.create_schedule(first, second)

        result = get_instructor_schedule_gap_minutes(
            self.instructor,
            schedule
        )

        self.assertEqual(result, 240)

    def test_get_instructor_schedule_gap_minutes_without_gaps(self):

        first = self.create_session(
            start="08:30",
            end="10:30"
        )

        second = self.create_session(
            start="10:30",
            end="12:30"
        )

        schedule = self.create_schedule(first, second)

        result = get_instructor_schedule_gap_minutes(
            self.instructor,
            schedule
        )

        self.assertEqual(result, 0)

if __name__ == "__main__":
    unittest.main()
