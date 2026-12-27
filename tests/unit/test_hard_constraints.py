
# run command: python -m unittest tests.unit.test_hard_constraints -v

import unittest
from datetime import time

from src.core.models import (
    StudentGroup,
    LabGroup,
    Course,
    Instructor,
    Room,
    TimeSlot,
    Availability,
    Session,
    ScheduleState,
    Specialization,
    RoomType,
    SessionType,
    Day,
)

from src.core.hard_constraints import (
    has_student_group_conflict,
    has_lab_group_conflict,
    has_instructor_conflict,
    has_room_conflict,
    is_instructor_available,
    is_room_available,
    is_within_working_hours,
    is_valid_session,
)


class TestHardConstraints(unittest.TestCase):

    def setUp(self):
        # Availability: Sunday, from 07:00 to 19:00
        # The wide range allows us to test working-hours violations too.
        self.availability = (
            Availability(
                Day.SUNDAY,
                TimeSlot(time(7, 0), time(19, 0))
            ),
        )

        # Student groups
        self.ai_group = StudentGroup(
            "AI4",
            Specialization.AI,
            4
        )

        self.se_group = StudentGroup(
            "SE4",
            Specialization.SE,
            4
        )

        # Lab groups
        self.lab_g1 = LabGroup("G1", self.ai_group)
        self.lab_g2 = LabGroup("G2", self.ai_group)
        self.se_lab_g1 = LabGroup("SE_G1", self.se_group)

        # Courses
        self.database = Course(
            "AI4_DB",
            "Database",
            self.ai_group,
            (self.lab_g1, self.lab_g2)
        )

        self.networks = Course(
            "AI4_NET",
            "Networks",
            self.ai_group,
            (self.lab_g1, self.lab_g2)
        )

        self.se_database = Course(
            "SE4_DB",
            "Database",
            self.se_group,
            (self.se_lab_g1,)
        )

        # Instructors
        self.instructor1 = Instructor(
            "I1",
            "Instructor 1",
            self.availability
        )

        self.instructor2 = Instructor(
            "I2",
            "Instructor 2",
            self.availability
        )

        # Rooms
        self.hall = Room(
            "H1",
            "Lecture Hall 1",
            RoomType.LECTURE_HALL,
            self.availability
        )

        self.lab_room1 = Room(
            "L1",
            "Lab 1",
            RoomType.LAB,
            self.availability
        )

        self.lab_room2 = Room(
            "L2",
            "Lab 2",
            RoomType.LAB,
            self.availability
        )

        # Common time slot: 08:30 - 10:30
        self.normal_time = TimeSlot(
            time(8, 30),
            time(10, 30)
        )

        self.schedule = ScheduleState(sessions=[])

    def make_session(
        self,
        course=None,
        instructor=None,
        room=None,
        session_type=SessionType.LECTURE,
        lab_group=None,
        time_slot=None,
        day=Day.SUNDAY
    ):
        """Helper method to create valid sessions."""

        if course is None:
            course = self.database

        if instructor is None:
            instructor = self.instructor1

        if time_slot is None:
            time_slot = self.normal_time

        if session_type == SessionType.LECTURE:
            if room is None:
                room = self.hall
        else:
            if room is None:
                room = self.lab_room1

            if lab_group is None:
                lab_group = self.lab_g1

        return Session(
            course=course,
            instructor=instructor,
            room=room,
            day=day,
            time_slot=time_slot,
            session_type=session_type,
            lab_group=lab_group
        )

    # --------------------------------
    # Student Group Conflict Tests
    # --------------------------------

    def test_lecture_lecture_conflict(self):
        existing = self.make_session()

        new_session = self.make_session(
            course=self.networks,
            instructor=self.instructor2
        )

        self.schedule.sessions = [existing]

        self.assertTrue(
            has_student_group_conflict(
                new_session,
                self.schedule
            )
        )

    def test_lecture_lab_conflict_different_courses(self):
        existing = self.make_session(
            session_type=SessionType.LECTURE
        )

        new_session = self.make_session(
            course=self.networks,
            session_type=SessionType.LAB,
            lab_group=self.lab_g1,
            instructor=self.instructor2
        )

        self.schedule.sessions = [existing]

        self.assertTrue(
            has_student_group_conflict(
                new_session,
                self.schedule
            )
        )

    def test_lab_lecture_conflict_different_courses(self):
        existing = self.make_session(
            course=self.networks,
            session_type=SessionType.LAB,
            lab_group=self.lab_g1
        )

        new_session = self.make_session(
            session_type=SessionType.LECTURE,
            instructor=self.instructor2
        )

        self.schedule.sessions = [existing]

        self.assertTrue(
            has_student_group_conflict(
                new_session,
                self.schedule
            )
        )

    def test_different_student_groups_no_conflict(self):
        existing = self.make_session(
            course=self.database
        )

        new_session = self.make_session(
            course=self.se_database,
            instructor=self.instructor2
        )

        self.schedule.sessions = [existing]

        self.assertFalse(
            has_student_group_conflict(
                new_session,
                self.schedule
            )
        )

    def test_lab_lab_no_student_group_conflict(self):
        existing = self.make_session(
            session_type=SessionType.LAB,
            lab_group=self.lab_g1
        )

        new_session = self.make_session(
            session_type=SessionType.LAB,
            lab_group=self.lab_g2,
            instructor=self.instructor2,
            room=self.lab_room2
        )

        self.schedule.sessions = [existing]

        self.assertFalse(
            has_student_group_conflict(
                new_session,
                self.schedule
            )
        )

    def test_non_overlapping_lectures_no_conflict(self):
        existing = self.make_session()

        new_session = self.make_session(
            course=self.networks,
            instructor=self.instructor2,
            time_slot=TimeSlot(
                time(10, 30),
                time(12, 30)
            )
        )

        self.schedule.sessions = [existing]

        self.assertFalse(
            has_student_group_conflict(
                new_session,
                self.schedule
            )
        )

    # --------------------------------
    # Lab Group Conflict Tests
    # --------------------------------

    def test_same_lab_group_conflict(self):
        existing = self.make_session(
            session_type=SessionType.LAB,
            lab_group=self.lab_g1
        )

        new_session = self.make_session(
            course=self.networks,
            session_type=SessionType.LAB,
            lab_group=self.lab_g1,
            instructor=self.instructor2,
            room=self.lab_room2
        )

        self.schedule.sessions = [existing]

        self.assertTrue(
            has_lab_group_conflict(
                new_session,
                self.schedule
            )
        )

    def test_different_lab_groups_no_conflict(self):
        existing = self.make_session(
            session_type=SessionType.LAB,
            lab_group=self.lab_g1
        )

        new_session = self.make_session(
            course=self.networks,
            session_type=SessionType.LAB,
            lab_group=self.lab_g2,
            instructor=self.instructor2,
            room=self.lab_room2
        )

        self.schedule.sessions = [existing]

        self.assertFalse(
            has_lab_group_conflict(
                new_session,
                self.schedule
            )
        )

    def test_non_lab_session_has_no_lab_group_conflict(self):
        new_session = self.make_session(
            session_type=SessionType.LECTURE
        )

        self.schedule.sessions = []

        self.assertFalse(
            has_lab_group_conflict(
                new_session,
                self.schedule
            )
        )

    # --------------------------------
    # Instructor Conflict Tests
    # --------------------------------

    def test_same_instructor_conflict(self):
        existing = self.make_session(
            session_type=SessionType.LAB,
            lab_group=self.lab_g1,
            room=self.lab_room1
        )

        new_session = self.make_session(
            course=self.networks,
            session_type=SessionType.LAB,
            lab_group=self.lab_g2,
            room=self.lab_room2
        )

        self.schedule.sessions = [existing]

        self.assertTrue(
            has_instructor_conflict(
                new_session,
                self.schedule
            )
        )

    def test_different_instructors_no_conflict(self):
        existing = self.make_session(
            instructor=self.instructor1
        )

        new_session = self.make_session(
            course=self.networks,
            instructor=self.instructor2
        )

        self.schedule.sessions = [existing]

        self.assertFalse(
            has_instructor_conflict(
                new_session,
                self.schedule
            )
        )

    # --------------------------------
    # Room Conflict Tests
    # --------------------------------

    def test_same_room_conflict(self):
        existing = self.make_session(
            course=self.database,
            instructor=self.instructor1,
            room=self.hall
        )

        new_session = self.make_session(
            course=self.se_database,
            instructor=self.instructor2,
            room=self.hall
        )

        self.schedule.sessions = [existing]

        self.assertTrue(
            has_room_conflict(
                new_session,
                self.schedule
            )
        )

    def test_different_rooms_no_conflict(self):
        existing = self.make_session(
            session_type=SessionType.LAB,
            lab_group=self.lab_g1,
            room=self.lab_room1
        )

        new_session = self.make_session(
            course=self.networks,
            session_type=SessionType.LAB,
            lab_group=self.lab_g2,
            instructor=self.instructor2,
            room=self.lab_room2
        )

        self.schedule.sessions = [existing]

        self.assertFalse(
            has_room_conflict(
                new_session,
                self.schedule
            )
        )

    # --------------------------------
    # Instructor Availability Tests
    # --------------------------------

    def test_instructor_available(self):
        session = self.make_session()

        self.assertTrue(is_instructor_available(session))

    def test_instructor_unavailable(self):
        session = self.make_session(day=Day.MONDAY)

        self.assertFalse(is_instructor_available(session))

    def test_instructor_available_only_if_full_session_fits(self):
        instructor = Instructor(
            "I3",
            "Instructor 3",
            (
                Availability(
                    Day.SUNDAY,
                    TimeSlot(time(9, 30), time(12, 30))
                ),
            )
        )

        session = self.make_session(instructor=instructor)

        self.assertFalse(is_instructor_available(session))

    # --------------------------------
    # Room Availability Tests
    # --------------------------------

    def test_room_available(self):
        session = self.make_session()

        self.assertTrue(is_room_available(session))

    def test_room_unavailable(self):
        unavailable_room = Room(
            "R2",
            "Unavailable Hall",
            RoomType.LECTURE_HALL,
            ()
        )

        session = self.make_session(room=unavailable_room)

        self.assertFalse(is_room_available(session))

    def test_room_available_only_if_full_session_fits(self):
        room = Room(
            "R3",
            "Partially Available Hall",
            RoomType.LECTURE_HALL,
            (
                Availability(
                    Day.SUNDAY,
                    TimeSlot(time(9, 30), time(12, 30))
                ),
            )
        )

        session = self.make_session(room=room)

        self.assertFalse(is_room_available(session))

    # --------------------------------
    # Working Hours Tests
    # --------------------------------

    def test_session_within_working_hours(self):
        session = self.make_session()

        self.assertTrue(
            is_within_working_hours(session)
        )

    def test_session_before_working_hours(self):
        session = self.make_session(
            time_slot=TimeSlot(
                time(7, 30),
                time(9, 30)
            )
        )

        self.assertFalse(
            is_within_working_hours(session)
        )

    def test_session_after_working_hours(self):
        session = self.make_session(
            time_slot=TimeSlot(
                time(16, 30),
                time(18, 30)
            )
        )

        self.assertFalse(
            is_within_working_hours(session)
        )

    def test_session_at_working_hours_boundaries(self):
        session = self.make_session(
            time_slot=TimeSlot(
                time(15, 30),
                time(17, 30)
            )
        )

        self.assertTrue(
            is_within_working_hours(session)
        )

    # --------------------------------
    # is_valid_session Tests
    # --------------------------------

    def test_valid_session_with_empty_schedule(self):
        session = self.make_session()

        self.assertTrue(
            is_valid_session(
                session,
                self.schedule
            )
        )

    def test_invalid_session_due_to_student_group_conflict(self):
        existing = self.make_session()

        new_session = self.make_session(
            course=self.networks,
            session_type=SessionType.LAB,
            lab_group=self.lab_g1,
            instructor=self.instructor2
        )

        self.schedule.sessions = [existing]

        self.assertFalse(
            is_valid_session(
                new_session,
                self.schedule
            )
        )

    def test_invalid_session_due_to_lab_group_conflict(self):
        existing = self.make_session(
            session_type=SessionType.LAB,
            lab_group=self.lab_g1
        )

        new_session = self.make_session(
            course=self.networks,
            session_type=SessionType.LAB,
            lab_group=self.lab_g1,
            instructor=self.instructor2,
            room=self.lab_room2
        )

        self.schedule.sessions = [existing]

        self.assertFalse(
            is_valid_session(
                new_session,
                self.schedule
            )
        )

    def test_invalid_session_due_to_instructor_conflict(self):
        existing = self.make_session(
            session_type=SessionType.LAB,
            lab_group=self.lab_g1,
            room=self.lab_room1
        )

        new_session = self.make_session(
            course=self.networks,
            session_type=SessionType.LAB,
            lab_group=self.lab_g2,
            room=self.lab_room2
        )

        self.schedule.sessions = [existing]

        self.assertFalse(
            is_valid_session(
                new_session,
                self.schedule
            )
        )

    def test_invalid_session_due_to_room_conflict(self):
        existing = self.make_session(
            course=self.database,
            instructor=self.instructor1,
            room=self.hall
        )

        new_session = self.make_session(
            course=self.se_database,
            instructor=self.instructor2,
            room=self.hall
        )

        self.schedule.sessions = [existing]

        self.assertFalse(
            is_valid_session(
                new_session,
                self.schedule
            )
        )

    def test_invalid_session_outside_working_hours(self):
        session = self.make_session(
            time_slot=TimeSlot(
                time(16, 30),
                time(18, 30)
            )
        )

        self.assertFalse(
            is_valid_session(
                session,
                self.schedule
            )
        )

    def test_invalid_session_due_to_instructor_unavailability(self):
        unavailable_instructor = Instructor(
            "I3",
            "Unavailable Instructor",
            ()
        )

        session = self.make_session(
            instructor=unavailable_instructor
        )

        self.assertFalse(
            is_valid_session(
                session,
                self.schedule
            )
        )

    def test_invalid_session_due_to_room_unavailability(self):
        unavailable_room = Room(
            "R3",
            "Unavailable Hall",
            RoomType.LECTURE_HALL,
            ()
        )

        session = self.make_session(room=unavailable_room)

        self.assertFalse(
            is_valid_session(
                session,
                self.schedule
            )
        )

    def test_different_lab_groups_can_have_parallel_sessions(self):
        existing = self.make_session(
            session_type=SessionType.LAB,
            lab_group=self.lab_g1,
            instructor=self.instructor1,
            room=self.lab_room1
        )

        new_session = self.make_session(
            course=self.networks,
            session_type=SessionType.LAB,
            lab_group=self.lab_g2,
            instructor=self.instructor2,
            room=self.lab_room2
        )

        self.schedule.sessions = [existing]

        self.assertTrue(
            is_valid_session(
                new_session,
                self.schedule
            )
        )


if __name__ == "__main__":
    unittest.main()
