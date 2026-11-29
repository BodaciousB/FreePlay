import unittest
from datetime import datetime
from CalendarService import Availability, User


class TestAvailability(unittest.TestCase):

    def setUp(self):
        self.start = datetime(2026, 11, 30, 18, 0)
        self.end = datetime(2026, 11, 30, 21, 0)
        self.availability = Availability("Monday", self.start, self.end)

    def test_create_availability(self):
        self.assertEqual(self.availability.dayOfWeek, "Monday")
        self.assertEqual(self.availability.startTime, self.start)
        self.assertEqual(self.availability.endTime, self.end)

    def test_update_availability(self):
        newStart = datetime(2026, 11, 30, 19, 0)
        newEnd = datetime(2026, 11, 30, 22, 0)

        self.availability.updateAvailability(newStart, newEnd)
        self.assertEqual(self.availability.startTime, newStart)
        self.assertEqual(self.availability.endTime, newEnd)

    def test_same_start_and_end(self):
        with self.assertRaises(ValueError):
            Availability("Monday", self.start, self.start)

    def test_invalid_time_range(self):
        with self.assertRaises(ValueError):
            Availability("Monday", self.end, self.start)

    def test_invalid_update(self):
        with self.assertRaises(ValueError):
            self.availability.updateAvailability(self.end, self.start)

    def test_create_availability_rejects_non_datetime_start(self):
        with self.assertRaises(TypeError):
            Availability("Monday", "18:00", self.end)

    def test_create_availability_rejects_non_datetime_end(self):
        with self.assertRaises(TypeError):
            Availability("Monday", self.start, "21:00")

    def test_update_availability_rejects_non_datetime_start(self):
        with self.assertRaises(TypeError):
            self.availability.updateAvailability("19:00", self.end)

    def test_update_availability_rejects_non_datetime_end(self):
        with self.assertRaises(TypeError):
            self.availability.updateAvailability(self.start, "22:00")

    def test_create_availability_rejects_two_strings(self):
        with self.assertRaises(TypeError):
            Availability("Monday", "18:00", "21:00")

    def test_update_availability_rejects_two_strings_and_keeps_original_times(self):
        originalStart = self.availability.startTime
        originalEnd = self.availability.endTime

        with self.assertRaises(TypeError):
            self.availability.updateAvailability("19:00", "22:00")

        self.assertEqual(self.availability.startTime, originalStart)
        self.assertEqual(self.availability.endTime, originalEnd)

    def test_update_availability_rejects_equal_times(self):
        with self.assertRaises(ValueError):
            self.availability.updateAvailability(self.start, self.start)

    def test_invalid_update_does_not_change_original_times(self):
        originalStart = self.availability.startTime
        originalEnd = self.availability.endTime

        with self.assertRaises(ValueError):
            self.availability.updateAvailability(self.end, self.start)

        self.assertEqual(self.availability.startTime, originalStart)
        self.assertEqual(self.availability.endTime, originalEnd)

class TestUser(unittest.TestCase):

    def setUp(self):
        self.user = User(1, "Alex", -7)

    def test_create_user(self):
        self.assertEqual(self.user.userID, 1)
        self.assertEqual(self.user.userName, "Alex")
        self.assertEqual(self.user.timeZone, -7)

    def test_update_time_zone(self):
        self.user.updateTimeZone(8)
        self.assertEqual(self.user.timeZone, 8)

    def test_empty_availability(self):
        self.assertEqual(self.user.getAvailability(), [])

if __name__ == "__main__":
    unittest.main()
