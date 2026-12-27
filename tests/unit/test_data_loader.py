# run command : python -m unittest tests.unit.test_data_loader -v
import json
import tempfile
import unittest
from pathlib import Path

from src.core.data_loader import load_data


class TestDataLoader(unittest.TestCase):

    def setUp(self):
        self.file_path = (
            Path(__file__).resolve().parents[2]
            / "data"
            / "test_cases.json"
        )

        with self.file_path.open("r", encoding="utf-8") as file:
            self.data = json.load(file)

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

    def test_load_data(self):
        result = load_data(str(self.file_path))

        self.assertEqual(len(result["student_groups"]), 1)
        self.assertEqual(len(result["lab_groups"]), 2)
        self.assertEqual(len(result["courses"]), 1)

    def test_load_instructors(self):
        result = load_data(str(self.file_path))

        self.assertEqual(len(result["instructors"]), 1)

        instructor = result["instructors"][0]

        self.assertEqual(instructor.instructor_id, "I1")
        self.assertEqual(instructor.name, "Ahmad")
        self.assertEqual(len(instructor.availability), 2)

    def test_load_rooms(self):
        result = load_data(str(self.file_path))

        self.assertEqual(len(result["rooms"]), 2)

        lecture_room = result["rooms"][0]
        lab_room = result["rooms"][1]

        self.assertEqual(lecture_room.room_type.value, "lecture_hall")
        self.assertEqual(lab_room.room_type.value, "lab")

    def test_load_availability_and_time_slots(self):
        result = load_data(str(self.file_path))

        instructor = result["instructors"][0]
        availability = instructor.availability[0]

        self.assertEqual(availability.day.value, "Sunday")
        self.assertEqual(availability.time_slot.start_time.hour, 8)
        self.assertEqual(availability.time_slot.start_time.minute, 30)
        self.assertEqual(availability.time_slot.end_time.hour, 12)
        self.assertEqual(availability.time_slot.end_time.minute, 30)

    def test_course_student_group_reference(self):
        result = load_data(str(self.file_path))

        course = result["courses"][0]
        student_group = result["student_groups"][0]

        self.assertIs(course.student_group, student_group)

    def test_course_lab_group_references(self):
        result = load_data(str(self.file_path))

        course = result["courses"][0]

        for lab_group in course.lab_groups:
            self.assertTrue(
                any(
                    lab_group is loaded_group
                    for loaded_group in result["lab_groups"]
                )
            )

    def test_invalid_student_group_reference(self):
        data = self.data.copy()
        data["lab_groups"] = [
            {
                "group_id": "G1",
                "student_group_id": "UNKNOWN"
            }
        ]

        with self.assertRaises(ValueError):
            self.load_temporary_data(data)

    def test_invalid_course_student_group_reference(self):
        data = self.data.copy()
        data["courses"] = [
            {
                "course_id": "C1",
                "name": "Test Course",
                "student_group_id": "UNKNOWN",
                "lab_group_ids": []
            }
        ]

        with self.assertRaises(ValueError):
            self.load_temporary_data(data)

    def test_invalid_course_lab_group_reference(self):
        data = self.data.copy()
        data["courses"] = [
            {
                "course_id": "C1",
                "name": "Test Course",
                "student_group_id": "AI_4",
                "lab_group_ids": ["UNKNOWN"]
            }
        ]

        with self.assertRaises(ValueError):
            self.load_temporary_data(data)

    def test_load_instructor_preferences(self):
        result = load_data(str(self.file_path))

        instructor = result["instructors"][0]

        self.assertEqual(len(instructor.preferences), 2)

        first_preference = instructor.preferences[0]

        self.assertEqual(first_preference.day.value, "Sunday")
        self.assertEqual(
            first_preference.time_slot.start_time.hour, 8
        )
        self.assertEqual(
            first_preference.time_slot.end_time.hour, 12
        )

    def test_instructor_without_preferences(self):
        data = self.data.copy()

        data["instructors"] = [
            {
                "instructor_id": "I2",
                "name": "Sara",
                "availability": [
                    {
                        "day": "Sunday",
                        "time_slot": {
                            "start_time": "08:30",
                            "end_time": "12:30"
                        }
                    }
                ]
            }
        ]

        result = self.load_temporary_data(data)

        instructor = result["instructors"][0]

        self.assertEqual(instructor.preferences, ())

if __name__ == "__main__":
    unittest.main()