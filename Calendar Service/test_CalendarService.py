import unittest
from datetime import datetime
from CalendarService import Availability, CalendarService, Room, User
from CalendarRepository.CalendarRepository import CalendarRepository
from Database import Database


class FakeMatchingService:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.roomIds = []

    def find_match(self, room_id):
        self.roomIds.append(room_id)
        if self.error is not None:
            raise self.error
        return self.result


class TestAvailability(unittest.TestCase):

    def setUp(self):
        self.start = datetime(2026, 11, 30, 18, 0)
        self.end = datetime(2026, 11, 30, 21, 0)
        self.new_start = datetime(2026, 11, 30, 19, 0)
        self.new_end = datetime(2026, 11, 30, 22, 0)
        self.room_id = "room-1"
        self.availability = Availability(
            "Monday", self.start, self.end, self.room_id
        )

    def test_create_availability(self):
        self.assertEqual(self.availability.dayOfWeek, "Monday")
        self.assertEqual(self.availability.startTime, self.start)
        self.assertEqual(self.availability.endTime, self.end)
        self.assertEqual(self.availability.roomId, self.room_id)

    def test_update_availability(self):
        self.availability.updateAvailability(self.new_start, self.new_end)
        self.assertEqual(self.availability.startTime, self.new_start)
        self.assertEqual(self.availability.endTime, self.new_end)
        self.assertEqual(self.availability.roomId, self.room_id)

    def test_create_rejects_equal_times(self):
        with self.assertRaises(ValueError):
            Availability("Monday", self.start, self.start, self.room_id)

    def test_create_rejects_reversed_times(self):
        with self.assertRaises(ValueError):
            Availability("Monday", self.end, self.start, self.room_id)

    def test_update_rejects_reversed_times(self):
        with self.assertRaises(ValueError):
            self.availability.updateAvailability(self.end, self.start)

    def test_create_rejects_string_start(self):
        with self.assertRaises(TypeError):
            Availability("Monday", "18:00", self.end, self.room_id)

    def test_create_rejects_string_end(self):
        with self.assertRaises(TypeError):
            Availability("Monday", self.start, "21:00", self.room_id)

    def test_update_rejects_string_start(self):
        with self.assertRaises(TypeError):
            self.availability.updateAvailability("19:00", self.end)

    def test_update_rejects_string_end(self):
        with self.assertRaises(TypeError):
            self.availability.updateAvailability(self.start, "22:00")

    def test_create_rejects_two_strings(self):
        with self.assertRaises(TypeError):
            Availability("Monday", "18:00", "21:00", self.room_id)

    def test_update_rejects_two_strings_without_changing_times(self):
        original_start = self.availability.startTime
        original_end = self.availability.endTime

        with self.assertRaises(TypeError):
            self.availability.updateAvailability("19:00", "22:00")

        self.assertEqual(self.availability.startTime, original_start)
        self.assertEqual(self.availability.endTime, original_end)

    def test_update_rejects_equal_times(self):
        with self.assertRaises(ValueError):
            self.availability.updateAvailability(self.start, self.start)

    def test_reversed_update_keeps_original_times(self):
        original_start = self.availability.startTime
        original_end = self.availability.endTime

        with self.assertRaises(ValueError):
            self.availability.updateAvailability(self.end, self.start)

        self.assertEqual(self.availability.startTime, original_start)
        self.assertEqual(self.availability.endTime, original_end)

class TestUser(unittest.TestCase):

    def setUp(self):
        self.user = User(1, "Alex", -7)
        self.first_availability = Availability(
            "Monday",
            datetime(2026, 11, 30, 18, 0),
            datetime(2026, 11, 30, 21, 0),
            "room-1",
        )
        self.second_availability = Availability(
            "Tuesday",
            datetime(2026, 12, 1, 18, 0),
            datetime(2026, 12, 1, 21, 0),
            "room-2",
        )

    def test_create_user(self):
        self.assertEqual(self.user.userID, 1)
        self.assertEqual(self.user.userName, "Alex")
        self.assertEqual(self.user.timeZone, -7)

    def test_update_time_zone(self):
        self.user.updateTimeZone(8)
        self.assertEqual(self.user.timeZone, 8)

    def test_empty_availability(self):
        self.assertEqual(self.user.getAvailability(), [])

    def test_add_one_availability(self):
        self.user.addAvailability(self.first_availability)
        self.assertEqual(self.user.getAvailability(), [self.first_availability])

    def test_add_multiple_availability_entries_preserves_order(self):
        self.user.addAvailability(self.first_availability)
        self.user.addAvailability(self.second_availability)
        self.assertEqual(
            self.user.getAvailability(),
            [self.first_availability, self.second_availability],
        )

    def test_add_availability_rejects_invalid_inputs_without_changing_list(self):
        self.user.addAvailability(self.first_availability)

        for invalid_availability in (None, "not an availability", 42, object()):
            with self.subTest(invalid_availability=invalid_availability):
                availability_before = self.user.getAvailability().copy()

                with self.assertRaises(TypeError):
                    self.user.addAvailability(invalid_availability)

                self.assertEqual(self.user.getAvailability(), availability_before)


class TestRoom(unittest.TestCase):

    def setUp(self):
        self.room = Room("room-1", "Friday Games", "FRI123")
        self.alex = User(1, "Alex", -7)
        self.sam = User(2, "Sam", 8)
        self.jordan = User(3, "Jordan", 1)
        self.current_availability = Availability(
            "Monday",
            datetime(2026, 11, 30, 18, 0),
            datetime(2026, 11, 30, 21, 0),
            self.room.roomId,
        )
        self.other_availability = Availability(
            "Tuesday",
            datetime(2026, 12, 1, 18, 0),
            datetime(2026, 12, 1, 21, 0),
            "room-2",
        )

    def test_room_keeps_matching_service(self):
        matching_service = FakeMatchingService()
        room = Room("room-1", "Friday Games", "FRI123", matching_service)
        self.assertIs(room.matchingService, matching_service)

    def test_match_uses_room_id(self):
        matching_service = FakeMatchingService()
        room = Room("room-1", "Friday Games", "FRI123", matching_service)
        room.calculateBestTime()
        self.assertEqual(matching_service.roomIds, ["room-1"])

    def test_match_returns_result(self):
        result = object()
        matching_service = FakeMatchingService(result=result)
        room = Room("room-1", "Friday Games", "FRI123", matching_service)
        self.assertIs(room.calculateBestTime(), result)

    def test_match_returns_none(self):
        matching_service = FakeMatchingService()
        room = Room("room-1", "Friday Games", "FRI123", matching_service)
        self.assertIsNone(room.calculateBestTime())

    def test_match_requires_service(self):
        with self.assertRaises(ValueError):
            self.room.calculateBestTime()

    def test_match_propagates_service_error(self):
        error = RuntimeError("Matching failed")
        matching_service = FakeMatchingService(error=error)
        room = Room("room-1", "Friday Games", "FRI123", matching_service)

        with self.assertRaises(RuntimeError) as raised:
            room.calculateBestTime()

        self.assertIs(raised.exception, error)

    def test_room_starts_empty(self):
        self.assertEqual(self.room.roomId, "room-1")
        self.assertEqual(self.room.roomName, "Friday Games")
        self.assertEqual(self.room.roomCode, "FRI123")
        self.assertEqual(self.room.members, [])

    def test_add_member(self):
        self.assertTrue(self.room.addMember(self.alex))
        self.assertEqual(self.room.members, [self.alex])

    def test_add_multiple_members(self):
        self.assertTrue(self.room.addMember(self.alex))
        self.assertTrue(self.room.addMember(self.sam))
        self.assertEqual(self.room.members, [self.alex, self.sam])

    def test_reject_duplicate_member(self):
        self.assertTrue(self.room.addMember(self.alex))
        self.assertFalse(self.room.addMember(self.alex))
        self.assertEqual(self.room.members, [self.alex])

    def test_reject_duplicate_user_id(self):
        first_user = self.alex
        second_user = User(1, "Sam", 8)

        self.assertTrue(self.room.addMember(first_user))
        self.assertFalse(self.room.addMember(second_user))
        self.assertEqual(self.room.members, [first_user])

    def test_reject_invalid_users_without_changing_members(self):
        self.room.addMember(self.alex)

        for invalid_user in (None, "not a user", 42, object()):
            with self.subTest(invalid_user=invalid_user):
                members_before = self.room.members.copy()

                with self.assertRaises(TypeError):
                    self.room.addMember(invalid_user)

                self.assertEqual(self.room.members, members_before)

    def test_missing_players_in_empty_room(self):
        self.assertEqual(self.room.getPlayersWithoutAvailability(), [])

    def test_all_members_missing_availability(self):
        self.room.addMember(self.alex)
        self.room.addMember(self.sam)
        self.assertEqual(
            self.room.getPlayersWithoutAvailability(),
            [self.alex, self.sam],
        )

    def test_no_members_missing_current_room_availability(self):
        self.room.addMember(self.alex)
        self.room.addMember(self.sam)
        self.alex.addAvailability(self.current_availability)
        self.sam.addAvailability(
            Availability(
                "Tuesday",
                datetime(2026, 12, 1, 18, 0),
                datetime(2026, 12, 1, 21, 0),
                self.room.roomId,
            )
        )
        self.assertEqual(self.room.getPlayersWithoutAvailability(), [])

    def test_some_members_missing_availability(self):
        self.room.addMember(self.alex)
        self.room.addMember(self.sam)
        self.alex.addAvailability(self.current_availability)
        self.assertEqual(
            self.room.getPlayersWithoutAvailability(),
            [self.sam],
        )

    def test_other_room_availability_does_not_count(self):
        self.room.addMember(self.alex)
        self.alex.addAvailability(self.other_availability)
        self.assertEqual(self.room.getPlayersWithoutAvailability(), [self.alex])

    def test_current_room_availability_counts(self):
        self.room.addMember(self.alex)
        self.alex.addAvailability(self.other_availability)
        self.alex.addAvailability(self.current_availability)
        self.assertEqual(self.room.getPlayersWithoutAvailability(), [])

    def test_missing_members_keep_membership_order(self):
        self.room.addMember(self.alex)
        self.room.addMember(self.sam)
        self.room.addMember(self.jordan)
        self.sam.addAvailability(self.current_availability)
        self.assertEqual(
            self.room.getPlayersWithoutAvailability(),
            [self.alex, self.jordan],
        )


class TestCalendarServiceIntegration(unittest.TestCase):
    def setUp(self):
        self.database = Database(db_path=":memory:")
        self.addCleanup(self.database.close)
        self.calendarService = CalendarService(
            CalendarRepository(self.database),
        )

    def test_room_availability_and_matching(self):
        user = self.calendarService.getOrCreateUser("Alex")
        self.assertEqual(user.userID, self.calendarService.getOrCreateUser(
            "alex"
        ).userID)

        room = self.calendarService.createRoom(user.userID, "Game Night")
        secondUser = self.calendarService.getOrCreateUser("Sam")
        joinedRoom = self.calendarService.joinRoom(
            secondUser.userID,
            room.roomCode,
        )
        self.assertEqual(joinedRoom.roomId, room.roomId)

        firstAvailability = Availability(
            "Monday",
            datetime.fromisoformat("2026-11-30T18:00:00+00:00"),
            datetime.fromisoformat("2026-11-30T20:00:00+00:00"),
            room.roomId,
        )
        self.calendarService.saveAvailability(user.userID, firstAvailability)

        loadedRoom = self.calendarService.getRoomForMember(
            secondUser.userID,
            room.roomCode,
        )
        self.assertEqual(
            loadedRoom.getPlayersWithoutAvailability(),
            [loadedRoom.members[1]],
        )
        retrievedAvailability = self.calendarService.getAvailability(
            user.userID,
            room.roomId,
        )
        self.assertEqual(len(retrievedAvailability), 1)
        self.assertEqual(
            (
                retrievedAvailability[0].dayOfWeek,
                retrievedAvailability[0].startTime.isoformat(),
                retrievedAvailability[0].endTime.isoformat(),
                retrievedAvailability[0].roomId,
            ),
            (
                "Monday",
                "2026-11-30T18:00:00+00:00",
                "2026-11-30T20:00:00+00:00",
                room.roomId,
            ),
        )

        self.calendarService.saveAvailability(
            secondUser.userID,
            Availability(
                "Monday",
                datetime.fromisoformat("2026-11-30T19:00:00+00:00"),
                datetime.fromisoformat("2026-11-30T21:00:00+00:00"),
                room.roomId,
            ),
        )
        loadedRoom = self.calendarService.getRoomForMember(
            secondUser.userID,
            room.roomCode,
        )
        self.assertEqual(loadedRoom.getPlayersWithoutAvailability(), [])
        match = loadedRoom.calculateBestTime()
        self.assertEqual(
            match.get_best_time(),
            "2026-11-30 19:00:00+00:00 - 2026-11-30 20:00:00+00:00",
        )
        self.assertEqual(match.get_available_player_count(), 2)

    def test_unknown_room_join_and_lookup(self):
        user = self.calendarService.getOrCreateUser("Alex")

        self.assertIsNone(self.calendarService.joinRoom(user.userID, "MISSING"))
        self.assertIsNone(
            self.calendarService.getRoomForMember(user.userID, "MISSING")
        )


if __name__ == "__main__":
    unittest.main()
