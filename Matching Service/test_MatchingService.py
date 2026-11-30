import unittest
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path


MODULE_PATH = Path(__file__).with_name("MatchingService.py")
SPEC = spec_from_file_location("matching_service_module", MODULE_PATH)
MODULE = module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
MatchResult = MODULE.MatchResult
MatchingService = MODULE.MatchingService


class FakeCalendarRepository:
    def __init__(self, available_times=None, error=None):
        self.available_times = available_times or {}
        self.error = error
        self.call_count = 0

    def get_available_times(self):
        self.call_count += 1
        if self.error is not None:
            raise self.error
        return self.available_times


class TestMatchResult(unittest.TestCase):
    def test_formats_a_single_best_time(self):
        result = MatchResult("18:00", "18:00", 3)

        self.assertEqual(result.get_best_time(), "18:00")
        self.assertEqual(result.get_available_player_count(), 3)

    def test_formats_a_time_range(self):
        result = MatchResult("18:00", "20:00", 2)

        self.assertEqual(result.get_best_time(), "18:00 - 20:00")

    def test_formats_no_match_as_an_empty_string(self):
        result = MatchResult(None, None, 0)

        self.assertEqual(result.get_best_time(), "")
        self.assertEqual(result.get_available_player_count(), 0)


class TestMatchingService(unittest.TestCase):
    def test_finds_time_shared_by_the_most_players(self):
        repository = FakeCalendarRepository(
            {
                "player-1": ["18:00", "19:00"],
                "player-2": ["19:00"],
                "player-3": ["19:00", "20:00"],
            }
        )
        service = MatchingService(repository)

        result = service.find_match()

        self.assertEqual(result.best_start_time, "19:00")
        self.assertEqual(result.best_end_time, "19:00")
        self.assertEqual(result.get_available_player_count(), 3)
        self.assertEqual(repository.call_count, 1)

    def test_counts_a_player_only_once_for_duplicate_times(self):
        repository = FakeCalendarRepository(
            {
                "player-1": ["18:00", "18:00", "19:00"],
                "player-2": ["19:00"],
            }
        )
        service = MatchingService(repository)

        result = service.find_match()

        self.assertEqual(result.best_start_time, "19:00")
        self.assertEqual(result.get_available_player_count(), 2)

    def test_finds_overlapping_times_across_players(self):
        repository = FakeCalendarRepository(
            {
                "player-1": ["18:00", "19:00", "20:00"],
                "player-2": ["19:00", "20:00", "21:00"],
            }
        )
        service = MatchingService(repository)

        result = service.find_match()

        self.assertIn(result.best_start_time, ["19:00", "20:00"])
        self.assertEqual(result.best_end_time, result.best_start_time)
        self.assertEqual(result.get_available_player_count(), 2)


    def test_returns_empty_match_when_there_are_no_available_times(self):
        service = MatchingService(FakeCalendarRepository({"player-1": []}))

        result = service.find_match()

        self.assertIsNone(result.best_start_time)
        self.assertIsNone(result.best_end_time)
        self.assertEqual(result.get_available_player_count(), 0)

    def test_propagates_repository_errors(self):
        error = RuntimeError("calendar lookup failed")
        repository = FakeCalendarRepository(error=error)
        service = MatchingService(repository)

        with self.assertRaises(RuntimeError) as raised:
            service.find_match()

        self.assertIs(raised.exception, error)
        self.assertEqual(repository.call_count, 1)


if __name__ == "__main__":
    unittest.main()
