import sys
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "Matching Service"))
sys.path.insert(0, str(ROOT / "CalendarRepository"))

from MatchingService import MatchResult, MatchingService


class TestMatchResult(unittest.TestCase):

    def test_defaults_to_no_match(self):
        result = MatchResult()

        self.assertIsNone(result.bestStartTime)
        self.assertIsNone(result.bestEndTime)
        self.assertEqual(result.availablePlayerCount, 0)


class TestMatchingService(unittest.TestCase):

    def setUp(self):
        self.repository = Mock()
        self.service = MatchingService(self.repository)
        self.base = datetime(2026, 11, 30, 18, 0)

    def availability(self, user_id, start_hour, end_hour):
        return SimpleNamespace(
            userId=user_id,
            startTime=datetime(2026, 11, 30, start_hour, 0),
            endTime=datetime(2026, 11, 30, end_hour, 0),
        )

    def test_calculate_best_time_with_no_availabilities(self):
        self.repository.getAllAvailabilities.return_value = []

        result = self.service.calculateBestTime()

        self.assertIsInstance(result, MatchResult)
        self.assertIsNone(result.bestStartTime)
        self.assertIsNone(result.bestEndTime)
        self.assertEqual(result.availablePlayerCount, 0)

    def test_calculate_best_time_finds_shared_range(self):
        self.repository.getAllAvailabilities.return_value = [
            self.availability(1, 18, 21),
            self.availability(2, 19, 22),
        ]

        result = self.service.calculateBestTime()

        self.assertEqual(result.bestStartTime, datetime(2026, 11, 30, 19, 0))
        self.assertEqual(result.bestEndTime, datetime(2026, 11, 30, 21, 0))
        self.assertEqual(result.availablePlayerCount, 2)

    def test_calculate_best_time_ignores_duplicate_entries_from_same_user(self):
        self.repository.getAllAvailabilities.return_value = [
            self.availability(1, 18, 22),
            self.availability(1, 18, 22),
            self.availability(2, 18, 20),
        ]

        result = self.service.calculateBestTime()

        self.assertEqual(result.availablePlayerCount, 2)

    def test_calculate_best_time_prefers_larger_available_user_count(self):
        self.repository.getAllAvailabilities.return_value = [
            self.availability(1, 18, 19),
            self.availability(2, 18, 19),
            self.availability(3, 20, 22),
        ]

        result = self.service.calculateBestTime()

        self.assertEqual(result.availablePlayerCount, 2)

    def test_get_available_player_count_at_inclusive_boundaries(self):
        self.repository.getAllAvailabilities.return_value = [
            self.availability(1, 18, 21),
            self.availability(2, 19, 22),
        ]

        count = self.service.getAvailablePlayerCount(
            datetime(2026, 11, 30, 19, 0),
            datetime(2026, 11, 30, 21, 0),
        )

        self.assertEqual(count, 2)

    def test_get_available_player_count_excludes_non_containers(self):
        self.repository.getAllAvailabilities.return_value = [
            self.availability(1, 18, 19),
            self.availability(2, 20, 22),
        ]

        count = self.service.getAvailablePlayerCount(
            datetime(2026, 11, 30, 18, 30),
            datetime(2026, 11, 30, 21, 0),
        )

        self.assertEqual(count, 0)

    def test_get_available_player_count_deduplicates_users(self):
        self.repository.getAllAvailabilities.return_value = [
            self.availability(1, 18, 22),
            self.availability(1, 18, 22),
        ]

        count = self.service.getAvailablePlayerCount(
            datetime(2026, 11, 30, 19, 0),
            datetime(2026, 11, 30, 20, 0),
        )

        self.assertEqual(count, 1)

    def test_methods_read_availabilities_once_per_call(self):
        self.repository.getAllAvailabilities.return_value = []

        self.service.calculateBestTime()
        self.service.getAvailablePlayerCount(self.base, self.base.replace(hour=19))

        self.assertEqual(self.repository.getAllAvailabilities.call_count, 2)


if __name__ == "__main__":
    unittest.main()
