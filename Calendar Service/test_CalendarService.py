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
        self.roomId = "room-1"
        self.availability = Availability("Monday", self.start, self.end, self.roomId)

    def test_create_availability(self):
        self.assertEqual(self.availability.dayOfWeek, "Monday")
        self.assertEqual(self.availability.startTime, self.start)
        self.assertEqual(self.availability.endTime, self.end)

    def test_create_availability_stores_room_id(self):
        self.assertEqual(self.availability.roomId, self.roomId)

    def test_update_availability(self):
        newStart = datetime(2026, 11, 30, 19, 0)
        newEnd = datetime(2026, 11, 30, 22, 0)

        self.availability.updateAvailability(newStart, newEnd)
        self.assertEqual(self.availability.startTime, newStart)
        self.assertEqual(self.availability.endTime, newEnd)

    def test_update_availability_does_not_change_room_id(self):
        originalRoomId = self.availability.roomId
        newStart = datetime(2026, 11, 30, 19, 0)
        newEnd = datetime(2026, 11, 30, 22, 0)

        self.availability.updateAvailability(newStart, newEnd)

        self.assertEqual(self.availability.roomId, originalRoomId)

    def test_same_start_and_end(self):
        with self.assertRaises(ValueError):
            Availability("Monday", self.start, self.start, self.roomId)

    def test_invalid_time_range(self):
        with self.assertRaises(ValueError):
            Availability("Monday", self.end, self.start, self.roomId)

    def test_invalid_update(self):
        with self.assertRaises(ValueError):
            self.availability.updateAvailability(self.end, self.start)

    def test_create_availability_rejects_non_datetime_start(self):
        with self.assertRaises(TypeError):
            Availability("Monday", "18:00", self.end, self.roomId)

    def test_create_availability_rejects_non_datetime_end(self):
        with self.assertRaises(TypeError):
            Availability("Monday", self.start, "21:00", self.roomId)

    def test_update_availability_rejects_non_datetime_start(self):
        with self.assertRaises(TypeError):
            self.availability.updateAvailability("19:00", self.end)

    def test_update_availability_rejects_non_datetime_end(self):
        with self.assertRaises(TypeError):
            self.availability.updateAvailability(self.start, "22:00")

    def test_create_availability_rejects_two_strings(self):
        with self.assertRaises(TypeError):
            Availability("Monday", "18:00", "21:00", self.roomId)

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

    def test_add_one_availability(self):
        availability = Availability(
            "Monday",
            datetime(2026, 11, 30, 18, 0),
            datetime(2026, 11, 30, 21, 0),
            "room-1",
        )

        self.user.addAvailability(availability)

        self.assertEqual(self.user.getAvailability(), [availability])

    def test_add_multiple_availability_entries_preserves_order(self):
        firstAvailability = Availability(
            "Monday",
            datetime(2026, 11, 30, 18, 0),
            datetime(2026, 11, 30, 21, 0),
            "room-1",
        )
        secondAvailability = Availability(
            "Tuesday",
            datetime(2026, 12, 1, 18, 0),
            datetime(2026, 12, 1, 21, 0),
            "room-2",
        )

        self.user.addAvailability(firstAvailability)
        self.user.addAvailability(secondAvailability)

        self.assertEqual(
            self.user.getAvailability(),
            [firstAvailability, secondAvailability],
        )

    def test_add_availability_rejects_invalid_inputs_without_changing_list(self):
        existingAvailability = Availability(
            "Monday",
            datetime(2026, 11, 30, 18, 0),
            datetime(2026, 11, 30, 21, 0),
            "room-1",
        )
        self.user.addAvailability(existingAvailability)

        for invalidAvailability in (None, "not an availability", 42, object()):
            with self.subTest(invalidAvailability=invalidAvailability):
                availabilityBefore = self.user.getAvailability().copy()

                with self.assertRaises(TypeError):
                    self.user.addAvailability(invalidAvailability)

                self.assertEqual(self.user.getAvailability(), availabilityBefore)


class TestRoom(unittest.TestCase):

    def setUp(self):
        self.room = Room("room-1", "Friday Games", "FRI123")

    def test_create_room_with_matching_service(self):
        matchingService = FakeMatchingService()

        room = Room("room-1", "Friday Games", "FRI123", matchingService)

        self.assertIs(room.matchingService, matchingService)

    def test_calculate_best_time_passes_room_id_once(self):
        matchingService = FakeMatchingService()
        room = Room("room-1", "Friday Games", "FRI123", matchingService)

        room.calculateBestTime()

        self.assertEqual(matchingService.roomIds, ["room-1"])

    def test_calculate_best_time_returns_matching_service_result(self):
        result = object()
        matchingService = FakeMatchingService(result=result)
        room = Room("room-1", "Friday Games", "FRI123", matchingService)

        self.assertIs(room.calculateBestTime(), result)

    def test_calculate_best_time_returns_none_when_service_returns_none(self):
        matchingService = FakeMatchingService()
        room = Room("room-1", "Friday Games", "FRI123", matchingService)

        self.assertIsNone(room.calculateBestTime())

    def test_calculate_best_time_without_service_raises_value_error(self):
        with self.assertRaises(ValueError):
            self.room.calculateBestTime()

    def test_calculate_best_time_does_not_swallow_service_exception(self):
        error = RuntimeError("Matching failed")
        matchingService = FakeMatchingService(error=error)
        room = Room("room-1", "Friday Games", "FRI123", matchingService)

        with self.assertRaises(RuntimeError) as raised:
            room.calculateBestTime()

        self.assertIs(raised.exception, error)

    def test_create_room_with_empty_members(self):
        self.assertEqual(self.room.roomId, "room-1")
        self.assertEqual(self.room.roomName, "Friday Games")
        self.assertEqual(self.room.roomCode, "FRI123")
        self.assertEqual(self.room.members, [])

    def test_add_first_member(self):
        user = User(1, "Alex", -7)

        self.assertTrue(self.room.addMember(user))
        self.assertEqual(self.room.members, [user])

    def test_add_multiple_different_members(self):
        firstUser = User(1, "Alex", -7)
        secondUser = User(2, "Sam", 8)

        self.assertTrue(self.room.addMember(firstUser))
        self.assertTrue(self.room.addMember(secondUser))
        self.assertEqual(self.room.members, [firstUser, secondUser])

    def test_add_same_member_twice(self):
        user = User(1, "Alex", -7)

        self.assertTrue(self.room.addMember(user))
        self.assertFalse(self.room.addMember(user))
        self.assertEqual(self.room.members, [user])

    def test_add_different_users_with_same_user_id(self):
        firstUser = User(1, "Alex", -7)
        secondUser = User(1, "Sam", 8)

        self.assertTrue(self.room.addMember(firstUser))
        self.assertFalse(self.room.addMember(secondUser))
        self.assertEqual(self.room.members, [firstUser])

    def test_reject_invalid_inputs_without_changing_members(self):
        existingUser = User(1, "Alex", -7)
        self.room.addMember(existingUser)

        for invalidUser in (None, "not a user", 42, object()):
            with self.subTest(invalidUser=invalidUser):
                membersBefore = self.room.members.copy()

                with self.assertRaises(TypeError):
                    self.room.addMember(invalidUser)

                self.assertEqual(self.room.members, membersBefore)

    def test_get_players_without_availability_returns_empty_for_empty_room(self):
        self.assertEqual(self.room.getPlayersWithoutAvailability(), [])

    def test_get_players_without_availability_when_none_have_availability(self):
        firstUser = User(1, "Alex", -7)
        secondUser = User(2, "Sam", 8)
        self.room.addMember(firstUser)
        self.room.addMember(secondUser)

        self.assertEqual(
            self.room.getPlayersWithoutAvailability(),
            [firstUser, secondUser],
        )

    def test_get_players_without_availability_when_all_have_current_room_availability(self):
        firstUser = User(1, "Alex", -7)
        secondUser = User(2, "Sam", 8)
        self.room.addMember(firstUser)
        self.room.addMember(secondUser)
        firstUser.addAvailability(
            Availability(
                "Monday",
                datetime(2026, 11, 30, 18, 0),
                datetime(2026, 11, 30, 21, 0),
                self.room.roomId,
            )
        )
        secondUser.addAvailability(
            Availability(
                "Tuesday",
                datetime(2026, 12, 1, 18, 0),
                datetime(2026, 12, 1, 21, 0),
                self.room.roomId,
            )
        )

        self.assertEqual(self.room.getPlayersWithoutAvailability(), [])

    def test_get_players_without_availability_when_some_members_have_availability(self):
        firstUser = User(1, "Alex", -7)
        secondUser = User(2, "Sam", 8)
        self.room.addMember(firstUser)
        self.room.addMember(secondUser)
        firstUser.addAvailability(
            Availability(
                "Monday",
                datetime(2026, 11, 30, 18, 0),
                datetime(2026, 11, 30, 21, 0),
                self.room.roomId,
            )
        )

        self.assertEqual(
            self.room.getPlayersWithoutAvailability(),
            [secondUser],
        )

    def test_get_players_without_availability_includes_other_room_only_entries(self):
        user = User(1, "Alex", -7)
        self.room.addMember(user)
        user.addAvailability(
            Availability(
                "Monday",
                datetime(2026, 11, 30, 18, 0),
                datetime(2026, 11, 30, 21, 0),
                "room-2",
            )
        )

        self.assertEqual(self.room.getPlayersWithoutAvailability(), [user])

    def test_get_players_with_current_and_other_room_entries_are_not_returned(self):
        user = User(1, "Alex", -7)
        self.room.addMember(user)
        user.addAvailability(
            Availability(
                "Monday",
                datetime(2026, 11, 30, 18, 0),
                datetime(2026, 11, 30, 21, 0),
                "room-2",
            )
        )
        user.addAvailability(
            Availability(
                "Tuesday",
                datetime(2026, 12, 1, 18, 0),
                datetime(2026, 12, 1, 21, 0),
                self.room.roomId,
            )
        )

        self.assertEqual(self.room.getPlayersWithoutAvailability(), [])

    def test_get_players_without_availability_preserves_membership_order(self):
        firstUser = User(1, "Alex", -7)
        secondUser = User(2, "Sam", 8)
        thirdUser = User(3, "Jordan", 1)
        self.room.addMember(firstUser)
        self.room.addMember(secondUser)
        self.room.addMember(thirdUser)
        secondUser.addAvailability(
            Availability(
                "Monday",
                datetime(2026, 11, 30, 18, 0),
                datetime(2026, 11, 30, 21, 0),
                self.room.roomId,
            )
        )

        self.assertEqual(
            self.room.getPlayersWithoutAvailability(),
            [firstUser, thirdUser],
        )


class TestCalendarServiceIntegration(unittest.TestCase):
    def setUp(self):
        self.database = Database(db_path=":memory:")
        self.addCleanup(self.database.close)
        self.calendarService = CalendarService(
            CalendarRepository(self.database),
        )

    def test_user_room_availability_matching_and_missing_members(self):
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

    def test_room_lookup_and_join_reject_unknown_or_nonmember_rooms(self):
        user = self.calendarService.getOrCreateUser("Alex")

        self.assertIsNone(self.calendarService.joinRoom(user.userID, "MISSING"))
        self.assertIsNone(
            self.calendarService.getRoomForMember(user.userID, "MISSING")
        )


if __name__ == "__main__":
    unittest.main()
