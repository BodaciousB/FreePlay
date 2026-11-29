import unittest
from datetime import datetime
from CalendarService import Availability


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

if __name__ == "__main__":
    unittest.main()