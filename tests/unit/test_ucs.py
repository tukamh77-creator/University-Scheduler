import copy
import json
import tempfile
import unittest
from datetime import time
from itertools import product
from pathlib import Path

from src.algorithms.ucs import (
    SearchStatus,
    build_candidate_sessions,
    build_session_requirements,
    uniform_cost_search,
)

from src.core.data_loader import load_data

from src.core.hard_constraints import is_valid_session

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

from src.evaluation.cost_function import (
    CostConfig,
    CostWeights,
    SessionRequirement,
    calculate_schedule_cost,
    calculate_transition_cost,
    get_cost_breakdown,
    get_violations,
)


class TestCostFunction(unittest.TestCase):

    def setUp(self):
        self.availability = tuple(
            Availability(day, TimeSlot(time(8, 30), time(17, 30)))
            for day in Day
        )

        self.student_group = StudentGroup("AI_4", Specialization.AI, 4)
        self.lab_groups = tuple(
            LabGroup(group_id, self.student_group)
            for group_id in ("G1", "G2", "G3")
        )
        self.course = Course(
            "C1",
            "Course 1",
            self.student_group,
            self.lab_groups
        )
        self.instructor = Instructor(
            "I1",
            "Instructor 1",
            self.availability
        )
        self.hall = Room(
            "R1",
            "Lecture Hall 1",
            RoomType.LECTURE_HALL,
            self.availability
        )
        self.lab_room = Room(
            "R2",
            "Lab 1",
            RoomType.LAB,
            self.availability
        )
        self.other_lab_room = Room(
            "R3",
            "Lab 2",
            RoomType.LAB,
            self.availability
        )

    def create_lab(
        self,
        lab_group,
        start="08:30",
        end="10:30",
        day=Day.SUNDAY,
        room=None
    ):
        return Session(
            course=self.course,
            instructor=self.instructor,
            room=room or self.lab_room,
            day=day,
            time_slot=TimeSlot(
                time.fromisoformat(start),
                time.fromisoformat(end)
            ),
            session_type=SessionType.LAB,
            lab_group=lab_group
        )

    def create_lecture(self, start, end, course=None, day=Day.SUNDAY):
        return Session(
            course=course or self.course,
            instructor=self.instructor,
            room=self.hall,
            day=day,
            time_slot=TimeSlot(
                time.fromisoformat(start),
                time.fromisoformat(end)
            ),
            session_type=SessionType.LECTURE
        )

    def get_step_costs(self, sessions):
        requirements = [
            SessionRequirement(
                session.course,
                session.session_type,
                session.lab_group
            )
            for session in sessions
        ]

        return [
            calculate_transition_cost(
                ScheduleState(sessions=sessions[:i]),
                session,
                tuple(requirements[i + 1:])
            )
            for i, session in enumerate(sessions)
        ]

    def test_invalid_weights(self):
        for value in (-1, float("nan"), float("inf")):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    CostWeights(student_gap=value)

    def test_weights_scale_the_violations(self):
        schedule = ScheduleState(sessions=[
            self.create_lab(self.lab_groups[0]),
            self.create_lab(self.lab_groups[1], "12:30", "14:30")
        ])
        config = CostConfig(weights=CostWeights(instructor_gap=10))

        self.assertEqual(
            get_violations(schedule)["instructor_gap"],
            2
        )
        self.assertEqual(
            get_cost_breakdown(schedule, config=config)["instructor_gap"],
            20
        )

    def test_empty_schedule_costs_nothing(self):
        self.assertEqual(
            calculate_schedule_cost(ScheduleState(sessions=[])),
            0
        )

    def test_violations_of_a_known_schedule(self):
        schedule = ScheduleState(sessions=[
            self.create_lecture("08:30", "10:30"),
            self.create_lab(self.lab_groups[0], "14:30", "17:30")
        ])

        violations = {
            name: amount
            for name, amount in get_violations(schedule).items()
            if amount
        }

        self.assertEqual(
            violations,
            {
                "student_gap": 4,
                "instructor_gap": 4,
                "student_late": 2,
                "instructor_late": 2
            }
        )
        self.assertEqual(
            calculate_schedule_cost(schedule),
            4 * 3 + 4 * 2 + 2 * 2 + 2 * 1
        )

    def test_room_change_is_counted_once(self):
        schedule = ScheduleState(sessions=[
            self.create_lab(self.lab_groups[0]),
            self.create_lab(
                self.lab_groups[1],
                "10:30",
                "12:30",
                room=self.other_lab_room
            )
        ])

        self.assertEqual(get_violations(schedule)["room_change"], 1)

    def test_students_without_lab_groups_are_included(self):
        course = Course("C2", "Course 2", self.student_group, ())
        schedule = ScheduleState(sessions=[
            self.create_lecture("08:30", "10:30", course),
            self.create_lecture("12:30", "14:30", course)
        ])

        self.assertEqual(get_violations(schedule)["student_gap"], 2)

    def test_filling_a_gap_has_no_negative_step(self):
        sessions = [
            self.create_lab(self.lab_groups[0], "08:30", "10:30"),
            self.create_lab(self.lab_groups[1], "14:30", "16:30"),
            self.create_lab(self.lab_groups[2], "10:30", "12:30")
        ]
        two_labs = ScheduleState(sessions=sessions[:2])
        three_labs = ScheduleState(sessions=sessions)

        self.assertLess(
            get_violations(three_labs)["instructor_gap"],
            get_violations(two_labs)["instructor_gap"]
        )

        last_requirement = SessionRequirement(
            self.course,
            SessionType.LAB,
            self.lab_groups[2]
        )
        self.assertEqual(
            get_violations(two_labs, (last_requirement,))["instructor_gap"],
            1
        )

        step_costs = self.get_step_costs(sessions)

        self.assertTrue(all(cost >= 0 for cost in step_costs))
        self.assertEqual(
            sum(step_costs),
            calculate_schedule_cost(three_labs)
        )

    def test_filling_a_missing_lab_day_has_no_negative_step(self):
        sessions = [
            self.create_lab(self.lab_groups[0], day=Day.SUNDAY),
            self.create_lab(self.lab_groups[1], day=Day.TUESDAY),
            self.create_lab(self.lab_groups[2], day=Day.MONDAY)
        ]
        step_costs = self.get_step_costs(sessions)

        self.assertTrue(all(cost >= 0 for cost in step_costs))
        self.assertEqual(
            sum(step_costs),
            calculate_schedule_cost(ScheduleState(sessions=sessions))
        )

    def test_transition_does_not_change_the_schedule(self):
        schedule = ScheduleState(sessions=[])

        calculate_transition_cost(
            schedule,
            self.create_lab(self.lab_groups[0])
        )

        self.assertEqual(schedule.sessions, [])


class TestUniformCostSearch(unittest.TestCase):

    def setUp(self):
        self.file_path = (
            Path(__file__).resolve().parents[2]
            / "data"
            / "test_cases.json"
        )

        with self.file_path.open("r", encoding="utf-8") as file:
            self.raw_data = json.load(file)

        self.data = load_data(str(self.file_path))

    def load_temporary_data(self, data):
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            suffix=".json",
            delete=False
        ) as file:
            json.dump(data, file)
            temp_path = file.name

        try:
            return load_data(temp_path)
        finally:
            Path(temp_path).unlink()

    def load_data_with_monday_window(self, start, end):
        data = copy.deepcopy(self.raw_data)

        for item in data["instructors"][0]["availability"]:
            if item["day"] == "Monday":
                item["time_slot"] = {
                    "start_time": start,
                    "end_time": end
                }

        return self.load_temporary_data(data)

    def get_all_valid_schedules(self, data):
        candidate_lists = [
            build_candidate_sessions(
                requirement,
                data["instructors"],
                data["rooms"]
            )
            for requirement in build_session_requirements(data["courses"])
        ]

        return [
            ScheduleState(sessions=list(sessions))
            for sessions in product(*candidate_lists)
            if all(
                is_valid_session(
                    session,
                    ScheduleState(sessions=list(sessions[:i]))
                )
                for i, session in enumerate(sessions)
            )
        ]

    def assert_no_solution(self, result):
        self.assertEqual(result.status, SearchStatus.NO_SOLUTION)
        self.assertIsNone(result.schedule)
        self.assertIsNone(result.total_cost)

    def test_schedule_is_complete(self):
        result = uniform_cost_search(self.data)

        self.assertEqual(result.status, SearchStatus.SOLVED)

        scheduled = [
            SessionRequirement(
                session.course,
                session.session_type,
                session.lab_group
            )
            for session in result.schedule.sessions
        ]

        self.assertCountEqual(
            scheduled,
            build_session_requirements(self.data["courses"])
        )

    def test_schedule_respects_hard_constraints(self):
        sessions = uniform_cost_search(self.data).schedule.sessions

        for session in sessions:
            others = ScheduleState(sessions=[
                other for other in sessions if other is not session
            ])

            self.assertTrue(is_valid_session(session, others))

    def test_cost_is_the_lowest_possible(self):
        configs = (
            CostConfig(),
            CostConfig(weights=CostWeights(instructor_preference=0)),
            CostConfig(weights=CostWeights(student_gap=0.1)),
            CostConfig(late_after=time(11, 30), max_sessions_per_day=1)
        )
        schedules = self.get_all_valid_schedules(self.data)

        for config in configs:
            with self.subTest(config=config):
                result = uniform_cost_search(self.data, config)

                self.assertAlmostEqual(
                    result.total_cost,
                    min(
                        calculate_schedule_cost(schedule, config=config)
                        for schedule in schedules
                    )
                )

    def test_reported_cost_matches_the_schedule(self):
        result = uniform_cost_search(self.data)

        self.assertAlmostEqual(
            result.total_cost,
            calculate_schedule_cost(result.schedule)
        )

    def test_path_cost_never_decreases(self):
        requirements = build_session_requirements(self.data["courses"])

        for schedule in self.get_all_valid_schedules(self.data):
            path_costs = [
                calculate_schedule_cost(
                    ScheduleState(sessions=schedule.sessions[:i]),
                    tuple(requirements[i:])
                )
                for i in range(len(requirements) + 1)
            ]

            self.assertEqual(path_costs[0], 0)
            self.assertEqual(path_costs, sorted(path_costs))

    def test_no_solution_without_a_lab_room(self):
        data = copy.deepcopy(self.raw_data)
        data["rooms"] = [
            room
            for room in data["rooms"]
            if room["room_type"] != "lab"
        ]

        self.assert_no_solution(
            uniform_cost_search(self.load_temporary_data(data))
        )

    def test_no_solution_when_labs_conflict(self):
        data = self.load_data_with_monday_window("10:30", "13:30")

        for requirement in build_session_requirements(data["courses"]):
            self.assertTrue(
                build_candidate_sessions(
                    requirement,
                    data["instructors"],
                    data["rooms"]
                )
            )

        result = uniform_cost_search(data)

        self.assert_no_solution(result)
        self.assertGreater(result.metrics.expanded_states, 1)

    def test_session_durations_can_be_restricted(self):
        result = uniform_cost_search(
            self.load_data_with_monday_window("10:30", "16:30"),
            durations=(180,)
        )

        self.assertEqual(result.status, SearchStatus.SOLVED)

        for session in result.schedule.sessions:
            self.assertEqual(
                session.time_slot.end_time.hour
                - session.time_slot.start_time.hour,
                3
            )

    def test_limit_is_not_reported_as_no_solution(self):
        result = uniform_cost_search(self.data, max_expanded_states=1)

        self.assertEqual(result.status, SearchStatus.LIMIT_REACHED)
        self.assertIsNone(result.schedule)
        self.assertEqual(result.metrics.expanded_states, 1)

    def test_no_courses(self):
        result = uniform_cost_search({**self.data, "courses": []})

        self.assertEqual(result.status, SearchStatus.SOLVED)
        self.assertEqual(result.schedule.sessions, [])
        self.assertEqual(result.total_cost, 0)

    def test_metrics(self):
        metrics = uniform_cost_search(self.data).metrics

        self.assertGreater(metrics.elapsed_seconds, 0)
        self.assertGreater(metrics.max_frontier_size, 1)

        self.assertEqual(
            metrics.visited_states,
            metrics.expanded_states + 1
        )

        self.assertLessEqual(
            metrics.visited_states,
            metrics.generated_states + 1
        )

    def test_results_are_repeatable(self):
        first = uniform_cost_search(self.data)
        second = uniform_cost_search(self.data)

        self.assertEqual(first.schedule, second.schedule)
        self.assertEqual(
            first.metrics.visited_states,
            second.metrics.visited_states
        )


if __name__ == "__main__":
    unittest.main()