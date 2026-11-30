import unittest
from datetime import datetime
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
        self.room_ids = []

    def get_available_times(self, room_id):
        self.call_count += 1
        self.room_ids.append(room_id)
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
    def test_returns_the_actual_overlap_range(self):
        repository = FakeCalendarRepository(
            {
                "player-1": [
                    (datetime(2026, 11, 30, 18), datetime(2026, 11, 30, 21))
                ],
                "player-2": [
                    (datetime(2026, 11, 30, 19), datetime(2026, 11, 30, 22))
                ],
            }
        )
        service = MatchingService(repository)

        result = service.find_match("room-1")

        self.assertEqual(result.best_start_time, datetime(2026, 11, 30, 19))
        self.assertEqual(result.best_end_time, datetime(2026, 11, 30, 21))
        self.assertEqual(result.get_available_player_count(), 2)
        self.assertEqual(repository.call_count, 1)
        self.assertEqual(repository.room_ids, ["room-1"])

    def test_prefers_the_range_with_the_most_players(self):
        repository = FakeCalendarRepository(
            {
                "player-1": [
                    (datetime(2026, 11, 30, 18), datetime(2026, 11, 30, 22))
                ],
                "player-2": [
                    (datetime(2026, 11, 30, 19), datetime(2026, 11, 30, 21))
                ],
                "player-3": [
                    (datetime(2026, 11, 30, 20), datetime(2026, 11, 30, 23))
                ],
            }
        )
        service = MatchingService(repository)

        result = service.find_match("room-1")

        self.assertEqual(result.best_start_time, datetime(2026, 11, 30, 20))
        self.assertEqual(result.best_end_time, datetime(2026, 11, 30, 21))
        self.assertEqual(result.get_available_player_count(), 3)

    def test_prefers_the_longest_range_when_player_counts_tie(self):
        repository = FakeCalendarRepository(
            {
                "player-1": [
                    (datetime(2026, 11, 30, 18), datetime(2026, 11, 30, 19)),
                    (datetime(2026, 11, 30, 20), datetime(2026, 11, 30, 22)),
                ],
                "player-2": [
                    (datetime(2026, 11, 30, 18), datetime(2026, 11, 30, 19)),
                    (datetime(2026, 11, 30, 20), datetime(2026, 11, 30, 22)),
                ],
            }
        )
        service = MatchingService(repository)

        result = service.find_match("room-1")

        self.assertEqual(result.best_start_time, datetime(2026, 11, 30, 20))
        self.assertEqual(result.best_end_time, datetime(2026, 11, 30, 22))
        self.assertEqual(result.get_available_player_count(), 2)

    def test_parses_iso_8601_availability_boundaries(self):
        repository = FakeCalendarRepository(
            {
                "player-1": [
                    ("2026-11-30T18:00:00+00:00", "2026-11-30T20:00:00+00:00")
                ],
                "player-2": [
                    ("2026-11-30T19:00:00+00:00", "2026-11-30T21:00:00+00:00")
                ],
            }
        )
        service = MatchingService(repository)

        result = service.find_match("room-1")

        self.assertEqual(
            result.best_start_time,
            datetime.fromisoformat("2026-11-30T19:00:00+00:00"),
        )
        self.assertEqual(
            result.best_end_time,
            datetime.fromisoformat("2026-11-30T20:00:00+00:00"),
        )
        self.assertEqual(result.get_available_player_count(), 2)

    def test_overlapping_ranges_for_one_player_are_counted_once(self):
        repository = FakeCalendarRepository(
            {
                "player-1": [
                    (datetime(2026, 11, 30, 18), datetime(2026, 11, 30, 21)),
                    (datetime(2026, 11, 30, 19), datetime(2026, 11, 30, 20)),
                ],
                "player-2": [
                    (datetime(2026, 11, 30, 19), datetime(2026, 11, 30, 22))
                ],
            }
        )
        service = MatchingService(repository)

        result = service.find_match("room-1")

        self.assertEqual(result.best_start_time, datetime(2026, 11, 30, 19))
        self.assertEqual(result.best_end_time, datetime(2026, 11, 30, 21))
        self.assertEqual(result.get_available_player_count(), 2)


    def test_returns_empty_match_when_there_are_no_available_times(self):
        service = MatchingService(FakeCalendarRepository({"player-1": []}))

        result = service.find_match("room-1")

        self.assertIsNone(result.best_start_time)
        self.assertIsNone(result.best_end_time)
        self.assertEqual(result.get_available_player_count(), 0)

    def test_propagates_repository_errors(self):
        error = RuntimeError("calendar lookup failed")
        repository = FakeCalendarRepository(error=error)
        service = MatchingService(repository)

        with self.assertRaises(RuntimeError) as raised:
            service.find_match("room-1")

        self.assertIs(raised.exception, error)
        self.assertEqual(repository.call_count, 1)


if __name__ == "__main__":
    unittest.main()
