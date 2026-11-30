import unittest
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
from unittest.mock import Mock


MODULE_PATH = Path(__file__).with_name("CalendarRepository.py")
LOADER = SourceFileLoader("calendar_repository_module", str(MODULE_PATH))
SPEC = spec_from_loader(LOADER.name, LOADER)
MODULE = module_from_spec(SPEC)
LOADER.exec_module(MODULE)
CalendarRepository = MODULE.CalendarRepository


class TestCalendarRepository(unittest.TestCase):
    def setUp(self):
        self.database = Mock()
        self.repository = CalendarRepository(self.database)

    def test_uses_injected_database(self):
        self.assertIs(self.repository.database, self.database)

    def test_get_calendar_forwards_arguments_and_returns_database_result(self):
        result = [{"day": "Monday"}]
        self.database.get_calendar.return_value = result

        actual = self.repository.get_calendar("player-1", room_id="room-1")

        self.assertIs(actual, result)
        self.database.get_calendar.assert_called_once_with(
            "player-1",
            room_id="room-1",
        )

    def test_save_calendar_forwards_calendar_and_returns_database_result(self):
        calendar = object()
        result = object()
        self.database.save_calendar.return_value = result

        actual = self.repository.save_calendar(calendar, player_id="player-1")

        self.assertIs(actual, result)
        self.database.save_calendar.assert_called_once_with(
            calendar,
            player_id="player-1",
        )

    def test_get_player_forwards_arguments_and_returns_database_result(self):
        result = {"id": "player-1"}
        self.database.get_player.return_value = result

        actual = self.repository.get_player("player-1", include_calendar=True)

        self.assertIs(actual, result)
        self.database.get_player.assert_called_once_with(
            "player-1",
            include_calendar=True,
        )

    def test_save_player_forwards_player_and_returns_database_result(self):
        player = object()
        result = object()
        self.database.save_player.return_value = result

        actual = self.repository.save_player(player, replace=True)

        self.assertIs(actual, result)
        self.database.save_player.assert_called_once_with(player, replace=True)

    def test_get_available_times_forwards_room_id(self):
        result = {
            "player-1": [("2026-11-30T18:00:00+00:00", "2026-11-30T20:00:00+00:00")]
        }
        self.database.get_available_times.return_value = result

        actual = self.repository.get_available_times("room-1")

        self.assertIs(actual, result)
        self.database.get_available_times.assert_called_once_with("room-1")

    def test_data_aliases_delegate_to_the_primary_methods(self):
        calendar = object()
        player = object()
        self.database.get_calendar.return_value = "calendar"
        self.database.save_calendar.return_value = "saved calendar"
        self.database.get_player.return_value = "player"
        self.database.save_player.return_value = "saved player"

        self.assertEqual(self.repository.get_calendar_data("room-1"), "calendar")
        self.assertEqual(
            self.repository.save_calendar_data(calendar, "room-1"),
            "saved calendar",
        )
        self.assertEqual(self.repository.get_player_data("player-1"), "player")
        self.assertEqual(
            self.repository.save_player_data(player, "player-1"),
            "saved player",
        )

        self.database.get_calendar.assert_called_once_with("room-1")
        self.database.save_calendar.assert_called_once_with(calendar, "room-1")
        self.database.get_player.assert_called_once_with("player-1")
        self.database.save_player.assert_called_once_with(player, "player-1")

    def test_database_errors_are_not_swallowed(self):
        error = RuntimeError("database unavailable")
        self.database.get_calendar.side_effect = error

        with self.assertRaises(RuntimeError) as raised:
            self.repository.get_calendar("player-1")

        self.assertIs(raised.exception, error)


if __name__ == "__main__":
    unittest.main()
