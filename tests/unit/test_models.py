# run command : python -m unittest tests.unit.test_models -v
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
    Room,
    TimeSlot,
    Availability,
    Session,
    ScheduleState,
)


class TestModels(unittest.TestCase):

    def setUp(self):
        # Student group and lab groups
        self.student_group = StudentGroup("AI_4",Specialization.AI, 4)

        self.lab1 = LabGroup("G1", self.student_group)
        self.lab2 = LabGroup("G2", self.student_group)

        # Course
        self.course = Course(
            "AI101",
            "Artificial Intelligence",
            self.student_group,
            (self.lab1, self.lab2)
        )

        # Availability
        self.availability = (
            Availability(
                Day.SUNDAY,
                TimeSlot(time(8, 30), time(17, 30))
            ),
        )

        # Instructor
        self.instructor = Instructor(
            "I1",
            "Instructor One",
            self.availability
        )

        # Rooms
        self.hall = Room(
            "R1",
            "Lecture Hall",
            RoomType.LECTURE_HALL,
            self.availability
        )

        self.lab_room = Room(
            "L1",
            "Computer Lab",
            RoomType.LAB,
            self.availability
        )

        # Valid time slots
        self.lecture_time = TimeSlot(
            time(8, 30),
            time(10, 30)
        )

        self.lab_time = TimeSlot(
            time(11, 30),
            time(13, 30)
        )

    def test_valid_models(self):
        self.assertEqual(self.student_group.year, 4)
        self.assertEqual(len(self.course.lab_groups), 2)
        self.assertEqual(self.lab1.student_group, self.student_group)

    def test_invalid_student_year(self):
        with self.assertRaises(ValueError):
            StudentGroup("AI_3",Specialization.AI, 3)

    def test_invalid_lab_group(self):
        another_group = StudentGroup("SE_4",Specialization.SE, 4)
        wrong_lab = LabGroup("G3", another_group)

        with self.assertRaises(ValueError):
            Course("C3", "Invalid", self.student_group, (wrong_lab,))

    def test_invalid_time_slot(self):
        with self.assertRaises(ValueError):
            TimeSlot(time(10, 30), time(9, 30))

    def test_valid_lecture(self):
        session = Session(
            self.course,
            self.instructor,
            self.hall,
            Day.SUNDAY,
            self.lecture_time,
            SessionType.LECTURE
        )
        self.assertEqual(session.session_type, SessionType.LECTURE)

    def test_valid_lab(self):
        session = Session(
            self.course,
            self.instructor,
            self.lab_room,
            Day.SUNDAY,
            self.lab_time,
            SessionType.LAB,
            self.lab1
        )
        self.assertEqual(session.lab_group, self.lab1)

    def test_lecture_wrong_room(self):
        with self.assertRaises(ValueError):
            Session(
                self.course,
                self.instructor,
                self.lab_room,
                Day.SUNDAY,
                self.lecture_time,
                SessionType.LECTURE
            )

    def test_lab_wrong_room(self):
        with self.assertRaises(ValueError):
            Session(
                self.course,
                self.instructor,
                self.hall,
                Day.SUNDAY,
                self.lab_time,
                SessionType.LAB,
                self.lab1
            )

    def test_lab_without_group(self):
        with self.assertRaises(ValueError):
            Session(
                self.course,
                self.instructor,
                self.lab_room,
                Day.SUNDAY,
                self.lab_time,
                SessionType.LAB
            )

    def test_lab_wrong_group(self):
        another_group = StudentGroup("SE_4",Specialization.SE, 4)
        wrong_lab = LabGroup("G3", another_group)

        with self.assertRaises(ValueError):
            Session(
                self.course,
                self.instructor,
                self.lab_room,
                Day.SUNDAY,
                self.lab_time,
                SessionType.LAB,
                wrong_lab
            )

    def test_wrong_lecture_duration(self):
        wrong_time = TimeSlot(time(8, 30), time(9, 30))

        with self.assertRaises(ValueError):
            Session(
                self.course,
                self.instructor,
                self.hall,
                Day.SUNDAY,
                wrong_time,
                SessionType.LECTURE
            )

    def test_schedule_state(self):
        lecture = Session(
            self.course,
            self.instructor,
            self.hall,
            Day.SUNDAY,
            self.lecture_time,
            SessionType.LECTURE
        )

        state = ScheduleState([lecture])

        self.assertEqual(len(state.sessions), 1)
        self.assertIs(state.sessions[0], lecture)

    def test_valid_three_hour_session(self):
        three_hour_time = TimeSlot(
            time(8, 30),
            time(11, 30)
        )

        session = Session(
            self.course,
            self.instructor,
            self.hall,
            Day.SUNDAY,
            three_hour_time,
            SessionType.LECTURE
        )

        self.assertEqual(session.time_slot, three_hour_time)

    def test_invalid_one_hour_session(self):
        one_hour_time = TimeSlot(
            time(8, 30),
            time(9, 30)
        )

        with self.assertRaisesRegex(
            ValueError,
            "Session duration must be 2 or 3 hours"
        ):
            Session(
                self.course,
                self.instructor,
                self.hall,
                Day.SUNDAY,
                one_hour_time,
                SessionType.LECTURE
            )

    def test_invalid_four_hour_session(self):
        four_hour_time = TimeSlot(
            time(8, 30),
            time(12, 30)
        )

        with self.assertRaisesRegex(
            ValueError,
            "Session duration must be 2 or 3 hours"
        ):
            Session(
                self.course,
                self.instructor,
                self.hall,
                Day.SUNDAY,
                four_hour_time,
                SessionType.LECTURE
            )

    def test_invalid_session_day(self):
        with self.assertRaisesRegex(ValueError, "Invalid working day"):
            Session(
                self.course,
                self.instructor,
                self.hall,
                "Sunday",
                self.lecture_time,
                SessionType.LECTURE
            )

    def test_invalid_session_type(self):
        with self.assertRaisesRegex(ValueError, "Invalid session type"):
            Session(
                self.course,
                self.instructor,
                self.hall,
                Day.SUNDAY,
                self.lecture_time,
                "lecture"
            )

    def test_valid_hourly_aligned_session(self):

        session = Session(
            self.course,
            self.instructor,
            self.hall,
            Day.SUNDAY,
            TimeSlot(time(9, 30), time(11, 30)),
            SessionType.LECTURE
        )

        self.assertEqual(
            session.time_slot.start_time,
            time(9, 30)
        )

    def test_invalid_hourly_alignment(self):

        with self.assertRaisesRegex(
            ValueError,
            "Session times must align with one-hour periods"
        ):
            Session(
                self.course,
                self.instructor,
                self.hall,
                Day.SUNDAY,
                TimeSlot(time(8, 45), time(10, 45)),
                SessionType.LECTURE
            )

if __name__ == "__main__":
    unittest.main()
