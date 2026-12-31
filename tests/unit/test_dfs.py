import unittest
from datetime import time

from src.algorithms.dfs import dfs
from src.algorithms.session_generator import generate_session_options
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
)


class TestDFS(unittest.TestCase):
    def setUp(self):
        self.student_group = StudentGroup("AI_4", Specialization.AI, 4)
        self.lab_group_1 = LabGroup("AI_4_G1", self.student_group)
        self.lab_group_2 = LabGroup("AI_4_G2", self.student_group)
        self.course = Course(
            "AI101", "Artificial Intelligence", self.student_group,
            (self.lab_group_1, self.lab_group_2)
        )

        self.availability = tuple(
            Availability(day, TimeSlot(time(8, 30), time(17, 30)))
            for day in Day
        )
        self.instructor = Instructor("I1", "Instructor One", self.availability)
        self.lecture_room = Room(
            "R1", "Lecture Hall", RoomType.LECTURE_HALL, self.availability
        )
        self.lab_room = Room("R2", "Lab", RoomType.LAB, self.availability)
        self.time_slot = TimeSlot(time(8, 30), time(10, 30))

    def create_lecture(self, day):
        return Session(
            self.course, self.instructor, self.lecture_room,
            day, self.time_slot, SessionType.LECTURE
        )

    def test_dfs_success(self):
        result, metrics = dfs([[self.create_lecture(Day.SUNDAY)]])
        self.assertIsNotNone(result)
        self.assertEqual(len(result.sessions), 1)
        self.assertEqual(metrics["visited_states"], 1)
        self.assertGreaterEqual(metrics["execution_time"], 0)
        self.assertGreaterEqual(metrics["memory_peak_bytes"], 0)

    def test_dfs_failure(self):
        options = [
            [self.create_lecture(Day.SUNDAY)],
            [self.create_lecture(Day.SUNDAY)],
        ]
        result, metrics = dfs(options)
        self.assertIsNone(result)
        self.assertGreater(metrics["visited_states"], 0)

    def test_dfs_backtracking(self):
        options = [
            [self.create_lecture(Day.SUNDAY), self.create_lecture(Day.MONDAY)],
            [self.create_lecture(Day.SUNDAY)],
        ]
        result, metrics = dfs(options)
        self.assertIsNotNone(result)
        self.assertEqual(result.sessions[0].day, Day.MONDAY)
        self.assertEqual(result.sessions[1].day, Day.SUNDAY)
        self.assertGreater(metrics["visited_states"], 2)

    def test_generate_options_from_input_data(self):
        instructors_by_course = {self.course.course_id: [self.instructor]}
        durations_by_course = {
            self.course.course_id: {"lecture": 2, "lab": 2}
        }

        options = generate_session_options(
            courses=[self.course],
            instructors_by_course=instructors_by_course,
            rooms=[self.lecture_room, self.lab_room],
            durations_by_course=durations_by_course,
        )

        # One lecture + one practical session for each of the two lab groups.
        self.assertEqual(len(options), 3)
        self.assertTrue(all(len(item) > 0 for item in options))
        self.assertEqual(options[0][0].session_type, SessionType.LECTURE)
        self.assertEqual(options[1][0].lab_group, self.lab_group_1)
        self.assertEqual(options[2][0].lab_group, self.lab_group_2)


if __name__ == "__main__":
    unittest.main()
