from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
import uuid
from datetime import datetime

from Database import Database as database_module
from Database.Database import get_connection


class TestGetConnection(unittest.TestCase):
    def setUp(self):
        self.connections = []

    def tearDown(self):
        for connection in self.connections:
            connection.close()

    def create_connection(self):
        connection = get_connection(":memory:")
        self.connections.append(connection)
        return connection

    def test_returns_sqlite_connection(self):
        connection = self.create_connection()

        self.assertIsInstance(connection, sqlite3.Connection)

    def test_enables_foreign_keys(self):
        connection = self.create_connection()

        foreign_keys_enabled = connection.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0]

        self.assertEqual(foreign_keys_enabled, 1)

    def test_enables_foreign_keys_for_every_connection(self):
        first_connection = self.create_connection()
        second_connection = self.create_connection()

        first_foreign_keys_enabled = first_connection.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0]
        second_foreign_keys_enabled = second_connection.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0]

        self.assertEqual(first_foreign_keys_enabled, 1)
        self.assertEqual(second_foreign_keys_enabled, 1)

    def test_uses_sqlite_row_factory(self):
        connection = self.create_connection()

        self.assertIs(connection.row_factory, sqlite3.Row)

    def test_query_results_can_be_accessed_by_column_name(self):
        connection = self.create_connection()

        row = connection.execute(
            "SELECT 1 AS userID, 'Alice' AS userName"
        ).fetchone()

        self.assertEqual(row["userID"], 1)
        self.assertEqual(row["userName"], "Alice")

    def test_in_memory_connections_do_not_share_data(self):
        first_connection = self.create_connection()
        second_connection = self.create_connection()

        first_connection.execute(
            "CREATE TABLE sample (value TEXT NOT NULL)"
        )
        first_connection.execute(
            "INSERT INTO sample (value) VALUES (?)",
            ("first connection data",),
        )

        second_connection.execute(
            "CREATE TABLE sample (value TEXT NOT NULL)"
        )
        rows = second_connection.execute(
            "SELECT value FROM sample"
        ).fetchall()

        self.assertEqual(rows, [])


class TestInitializeDatabase(unittest.TestCase):
    def setUp(self):
        self.connection = get_connection(":memory:")

    def tearDown(self):
        self.connection.close()

    def initialize_database(self):
        database_module.initialize_database(self.connection)

    def insert_user(self, user_name="Alice", time_zone=0):
        cursor = self.connection.execute(
            "INSERT INTO Users (userName, timeZone) VALUES (?, ?)",
            (user_name, time_zone),
        )
        return cursor.lastrowid

    def insert_room(self, room_id="room-1", room_name="Game Room",
                    room_code="PLAY1"):
        self.connection.execute(
            "INSERT INTO Rooms (roomId, roomName, roomCode) "
            "VALUES (?, ?, ?)",
            (room_id, room_name, room_code),
        )
        return room_id

    def add_member(self, user_id, room_id):
        self.connection.execute(
            "INSERT INTO RoomMembers (userID, roomId) VALUES (?, ?)",
            (user_id, room_id),
        )

    def add_availability(
        self,
        user_id,
        room_id,
        start_time="2026-11-30T01:00:00+00:00",
        end_time="2026-11-30T02:00:00+00:00",
        day_of_week="Monday",
    ):
        self.connection.execute(
            "INSERT INTO Availability "
            "(userID, roomId, dayOfWeek, startTime, endTime) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, room_id, day_of_week, start_time, end_time),
        )

    def test_creates_all_four_tables(self):
        self.initialize_database()

        rows = self.connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = ? AND name IN (?, ?, ?, ?)",
            ("table", "Users", "Rooms", "RoomMembers", "Availability"),
        ).fetchall()
        table_names = {row["name"] for row in rows}

        self.assertEqual(
            table_names,
            {"Users", "Rooms", "RoomMembers", "Availability"},
        )

    def test_running_twice_does_not_delete_existing_data(self):
        self.initialize_database()
        self.insert_user("Alice")

        self.initialize_database()

        row = self.connection.execute(
            "SELECT userName FROM Users WHERE userName = ?",
            ("Alice",),
        ).fetchone()
        self.assertEqual(row["userName"], "Alice")

    def test_inserts_valid_users_rooms_memberships_and_availability(self):
        self.initialize_database()
        user_id = self.insert_user()
        room_id = self.insert_room()
        self.add_member(user_id, room_id)
        self.add_availability(user_id, room_id)

        user_count = self.connection.execute(
            "SELECT COUNT(*) FROM Users"
        ).fetchone()[0]
        room_count = self.connection.execute(
            "SELECT COUNT(*) FROM Rooms"
        ).fetchone()[0]
        member_count = self.connection.execute(
            "SELECT COUNT(*) FROM RoomMembers"
        ).fetchone()[0]
        availability_count = self.connection.execute(
            "SELECT COUNT(*) FROM Availability"
        ).fetchone()[0]

        self.assertEqual(user_count, 1)
        self.assertEqual(room_count, 1)
        self.assertEqual(member_count, 1)
        self.assertEqual(availability_count, 1)

    def test_user_can_join_multiple_rooms(self):
        self.initialize_database()
        user_id = self.insert_user()
        first_room_id = self.insert_room(
            room_id="room-1",
            room_name="First Room",
            room_code="PLAY1",
        )
        second_room_id = self.insert_room(
            room_id="room-2",
            room_name="Second Room",
            room_code="PLAY2",
        )

        self.add_member(user_id, first_room_id)
        self.add_member(user_id, second_room_id)

        member_count = self.connection.execute(
            "SELECT COUNT(*) FROM RoomMembers WHERE userID = ?",
            (user_id,),
        ).fetchone()[0]
        self.assertEqual(member_count, 2)

    def test_user_can_have_multiple_availability_entries(self):
        self.initialize_database()
        user_id = self.insert_user()
        room_id = self.insert_room()
        self.add_member(user_id, room_id)

        self.add_availability(
            user_id,
            room_id,
            "2026-11-30T01:00:00+00:00",
            "2026-11-30T02:00:00+00:00",
        )
        self.add_availability(
            user_id,
            room_id,
            "2026-12-01T01:00:00+00:00",
            "2026-12-01T02:00:00+00:00",
            "Tuesday",
        )

        availability_count = self.connection.execute(
            "SELECT COUNT(*) FROM Availability "
            "WHERE userID = ? AND roomId = ?",
            (user_id, room_id),
        ).fetchone()[0]
        self.assertEqual(availability_count, 2)

    def test_duplicate_usernames_and_room_codes_are_rejected(self):
        self.initialize_database()
        self.insert_user("Alice")
        self.insert_room(room_code="PLAY1")

        duplicate_usernames = ("Alice", "ALICE")
        duplicate_room_codes = ("PLAY1", "play1")

        for user_name in duplicate_usernames:
            with self.subTest(user_name=user_name):
                with self.assertRaises(sqlite3.IntegrityError):
                    self.connection.execute(
                        "INSERT INTO Users (userName, timeZone) "
                        "VALUES (?, ?)",
                        (user_name, 0),
                    )

        for room_code in duplicate_room_codes:
            with self.subTest(room_code=room_code):
                with self.assertRaises(sqlite3.IntegrityError):
                    self.connection.execute(
                        "INSERT INTO Rooms (roomId, roomName, roomCode) "
                        "VALUES (?, ?, ?)",
                        (f"room-{room_code}", "Another Room", room_code),
                    )

    def test_duplicate_room_membership_is_rejected(self):
        self.initialize_database()
        user_id = self.insert_user()
        room_id = self.insert_room()
        self.add_member(user_id, room_id)

        with self.assertRaises(sqlite3.IntegrityError):
            self.add_member(user_id, room_id)

    def test_memberships_require_existing_users_and_rooms(self):
        self.initialize_database()
        user_id = self.insert_user()
        room_id = self.insert_room()

        with self.assertRaises(sqlite3.IntegrityError):
            self.add_member(user_id + 1, room_id)

        with self.assertRaises(sqlite3.IntegrityError):
            self.add_member(user_id, "missing-room")

    def test_availability_requires_room_membership(self):
        self.initialize_database()
        user_id = self.insert_user()
        room_id = self.insert_room()

        with self.assertRaises(sqlite3.IntegrityError):
            self.add_availability(user_id, room_id)

    def test_required_fields_reject_null_and_blank_values(self):
        self.initialize_database()
        user_id = self.insert_user()
        room_id = self.insert_room()
        self.add_member(user_id, room_id)

        invalid_rows = [
            (
                "INSERT INTO Users (userName, timeZone) VALUES (?, ?)",
                (None, 0),
            ),
            (
                "INSERT INTO Users (userName, timeZone) VALUES (?, ?)",
                ("", 0),
            ),
            (
                "INSERT INTO Users (userName, timeZone) VALUES (?, ?)",
                ("   ", 0),
            ),
            (
                "INSERT INTO Users (userName, timeZone) VALUES (?, ?)",
                ("Another User", None),
            ),
            (
                "INSERT INTO Rooms (roomId, roomName, roomCode) "
                "VALUES (?, ?, ?)",
                (None, "Room", "ROOM1"),
            ),
            (
                "INSERT INTO Rooms (roomId, roomName, roomCode) "
                "VALUES (?, ?, ?)",
                ("room-2", None, "ROOM2"),
            ),
            (
                "INSERT INTO Rooms (roomId, roomName, roomCode) "
                "VALUES (?, ?, ?)",
                ("room-2", "", "ROOM2"),
            ),
            (
                "INSERT INTO Rooms (roomId, roomName, roomCode) "
                "VALUES (?, ?, ?)",
                ("room-2", "   ", "ROOM2"),
            ),
            (
                "INSERT INTO Rooms (roomId, roomName, roomCode) "
                "VALUES (?, ?, ?)",
                ("room-2", "Room", None),
            ),
            (
                "INSERT INTO Rooms (roomId, roomName, roomCode) "
                "VALUES (?, ?, ?)",
                ("room-2", "Room", ""),
            ),
            (
                "INSERT INTO Rooms (roomId, roomName, roomCode) "
                "VALUES (?, ?, ?)",
                ("room-2", "Room", "   "),
            ),
            (
                "INSERT INTO RoomMembers (userID, roomId) VALUES (?, ?)",
                (None, room_id),
            ),
            (
                "INSERT INTO RoomMembers (userID, roomId) VALUES (?, ?)",
                (user_id, None),
            ),
            (
                "INSERT INTO Availability "
                "(userID, roomId, dayOfWeek, startTime, endTime) "
                "VALUES (?, ?, ?, ?, ?)",
                (None, room_id, "Monday", "2026-11-30T01:00:00+00:00",
                 "2026-11-30T02:00:00+00:00"),
            ),
            (
                "INSERT INTO Availability "
                "(userID, roomId, dayOfWeek, startTime, endTime) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, None, "Monday", "2026-11-30T01:00:00+00:00",
                 "2026-11-30T02:00:00+00:00"),
            ),
            (
                "INSERT INTO Availability "
                "(userID, roomId, dayOfWeek, startTime, endTime) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, room_id, None, "2026-11-30T01:00:00+00:00",
                 "2026-11-30T02:00:00+00:00"),
            ),
            (
                "INSERT INTO Availability "
                "(userID, roomId, dayOfWeek, startTime, endTime) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, room_id, "", "2026-11-30T01:00:00+00:00",
                 "2026-11-30T02:00:00+00:00"),
            ),
            (
                "INSERT INTO Availability "
                "(userID, roomId, dayOfWeek, startTime, endTime) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, room_id, "   ", "2026-11-30T01:00:00+00:00",
                 "2026-11-30T02:00:00+00:00"),
            ),
            (
                "INSERT INTO Availability "
                "(userID, roomId, dayOfWeek, startTime, endTime) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, room_id, "Monday", None,
                 "2026-11-30T02:00:00+00:00"),
            ),
            (
                "INSERT INTO Availability "
                "(userID, roomId, dayOfWeek, startTime, endTime) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, room_id, "Monday", "",
                 "2026-11-30T02:00:00+00:00"),
            ),
            (
                "INSERT INTO Availability "
                "(userID, roomId, dayOfWeek, startTime, endTime) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, room_id, "Monday", "   ",
                 "2026-11-30T02:00:00+00:00"),
            ),
            (
                "INSERT INTO Availability "
                "(userID, roomId, dayOfWeek, startTime, endTime) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, room_id, "Monday",
                 "2026-11-30T01:00:00+00:00", None),
            ),
            (
                "INSERT INTO Availability "
                "(userID, roomId, dayOfWeek, startTime, endTime) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, room_id, "Monday",
                 "2026-11-30T01:00:00+00:00", ""),
            ),
            (
                "INSERT INTO Availability "
                "(userID, roomId, dayOfWeek, startTime, endTime) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, room_id, "Monday",
                 "2026-11-30T01:00:00+00:00", "   "),
            ),
        ]

        for statement, values in invalid_rows:
            with self.subTest(statement=statement, values=values):
                with self.assertRaises(sqlite3.IntegrityError):
                    self.connection.execute(statement, values)

    def test_valid_utc_timestamps_are_stored_unchanged(self):
        self.initialize_database()
        user_id = self.insert_user()
        room_id = self.insert_room()
        self.add_member(user_id, room_id)
        start_time = "2026-11-30T01:00:00+00:00"
        end_time = "2026-11-30T02:00:00+00:00"

        self.add_availability(
            user_id,
            room_id,
            start_time,
            end_time,
        )

        row = self.connection.execute(
            "SELECT startTime, endTime FROM Availability "
            "WHERE userID = ? AND roomId = ?",
            (user_id, room_id),
        ).fetchone()
        self.assertEqual(row["startTime"], start_time)
        self.assertEqual(row["endTime"], end_time)

    def test_equal_and_reversed_time_ranges_are_rejected(self):
        self.initialize_database()
        user_id = self.insert_user()
        room_id = self.insert_room()
        self.add_member(user_id, room_id)
        invalid_ranges = [
            ("2026-11-30T01:00:00+00:00", "2026-11-30T01:00:00+00:00"),
            ("2026-11-30T02:00:00+00:00", "2026-11-30T01:00:00+00:00"),
        ]

        for start_time, end_time in invalid_ranges:
            with self.subTest(start_time=start_time, end_time=end_time):
                with self.assertRaises(sqlite3.IntegrityError):
                    self.add_availability(
                        user_id,
                        room_id,
                        start_time,
                        end_time,
                    )

    def test_deleting_referenced_user_or_room_is_rejected(self):
        self.initialize_database()
        user_id = self.insert_user()
        room_id = self.insert_room()
        self.add_member(user_id, room_id)
        self.add_availability(user_id, room_id)

        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "DELETE FROM Users WHERE userID = ?",
                (user_id,),
            )

        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "DELETE FROM Rooms WHERE roomId = ?",
                (room_id,),
            )

        user_count = self.connection.execute(
            "SELECT COUNT(*) FROM Users WHERE userID = ?",
            (user_id,),
        ).fetchone()[0]
        room_count = self.connection.execute(
            "SELECT COUNT(*) FROM Rooms WHERE roomId = ?",
            (room_id,),
        ).fetchone()[0]
        member_count = self.connection.execute(
            "SELECT COUNT(*) FROM RoomMembers "
            "WHERE userID = ? AND roomId = ?",
            (user_id, room_id),
        ).fetchone()[0]
        availability_count = self.connection.execute(
            "SELECT COUNT(*) FROM Availability "
            "WHERE userID = ? AND roomId = ?",
            (user_id, room_id),
        ).fetchone()[0]

        self.assertEqual(user_count, 1)
        self.assertEqual(room_count, 1)
        self.assertEqual(member_count, 1)
        self.assertEqual(availability_count, 1)


class TestDatabaseClass(unittest.TestCase):
    def create_database(self, db_path=":memory:"):
        database = database_module(db_path=db_path)
        self.addCleanup(database.close)
        return database

    def test_package_level_import_is_database_class(self):
        self.assertTrue(isinstance(database_module, type))

    def test_database_class_can_be_constructed_with_memory_path(self):
        database = self.create_database()

        self.assertIsInstance(database.connection, sqlite3.Connection)

    def test_database_class_initializes_all_existing_tables(self):
        database = self.create_database()

        rows = database.connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = ? AND name IN (?, ?, ?, ?)",
            ("table", "Users", "Rooms", "RoomMembers", "Availability"),
        ).fetchall()

        self.assertEqual(
            {row["name"] for row in rows},
            {"Users", "Rooms", "RoomMembers", "Availability"},
        )

    def test_database_class_uses_injected_temporary_path(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "test-freeplay.db"
            database = database_module(db_path=db_path)
            try:
                self.assertTrue(db_path.exists())
                tables = database.connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = ?",
                    ("table",),
                ).fetchall()
                self.assertEqual(
                    {row["name"] for row in tables},
                    {"Users", "Rooms", "RoomMembers", "Availability"},
                )
            finally:
                database.close()

    def test_importing_package_and_module_does_not_open_connection(self):
        import_code = """
import sqlite3
from unittest.mock import patch

with patch.object(sqlite3, "connect") as connect:
    import Database
    import Database.Database
    assert not connect.called
"""
        result = subprocess.run(
            [sys.executable, "-c", import_code],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)

    def test_existing_module_functions_and_imports_remain_available(self):
        from Database.Database import (
            get_connection as module_get_connection,
            initialize_database as module_initialize_database,
        )

        self.assertIs(module_get_connection, get_connection)
        self.assertTrue(callable(database_module.initialize_database))
        self.assertTrue(callable(module_initialize_database))

        connection = get_connection(":memory:")
        self.addCleanup(connection.close)
        database_module.initialize_database(connection)
        module_initialize_database(connection)

        row = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = ? AND name = ?",
            ("table", "Users"),
        ).fetchone()
        self.assertEqual(row["name"], "Users")

    def test_close_closes_the_database_connection(self):
        database = self.create_database()
        connection = database.connection

        database.close()

        with self.assertRaises(sqlite3.ProgrammingError):
            connection.execute("SELECT 1")


class TestUserCRUD(unittest.TestCase):
    def setUp(self):
        self.database = database_module(db_path=":memory:")

    def tearDown(self):
        self.database.close()

    def test_save_user_and_get_user_by_id(self):
        user_id = self.database.save_user("Alex", -7)

        self.assertEqual(
            self.database.get_user(user_id=user_id),
            {
                "userID": user_id,
                "userName": "Alex",
                "timeZone": -7,
            },
        )

    def test_get_user_by_username(self):
        user_id = self.database.save_user("Sam", 8)

        self.assertEqual(
            self.database.get_user(user_name="Sam"),
            {
                "userID": user_id,
                "userName": "Sam",
                "timeZone": 8,
            },
        )

    def test_username_lookup_is_case_insensitive(self):
        user_id = self.database.save_user("Jordan", 1)

        user = self.database.get_user(user_name="jOrDaN")

        self.assertEqual(user["userID"], user_id)
        self.assertEqual(user["userName"], "Jordan")

    def test_get_user_returns_none_for_missing_user(self):
        self.assertIsNone(self.database.get_user(user_id=999))
        self.assertIsNone(self.database.get_user(user_name="Missing"))

    def test_get_user_requires_exactly_one_lookup_argument(self):
        with self.assertRaises(ValueError):
            self.database.get_user()

        with self.assertRaises(ValueError):
            self.database.get_user(user_id=1, user_name="Alex")

    def test_duplicate_usernames_are_rejected_without_overwriting(self):
        user_id = self.database.save_user("Alex", -7)

        with self.assertRaises(sqlite3.IntegrityError):
            self.database.save_user("Alex", 8)

        with self.assertRaises(sqlite3.IntegrityError):
            self.database.save_user("aLeX", 8)

        self.assertEqual(
            self.database.get_user(user_id=user_id),
            {
                "userID": user_id,
                "userName": "Alex",
                "timeZone": -7,
            },
        )

    def test_empty_and_whitespace_usernames_are_rejected(self):
        for user_name in ("", "   "):
            with self.subTest(user_name=user_name):
                with self.assertRaises(sqlite3.IntegrityError):
                    self.database.save_user(user_name, 0)

    def test_sql_injection_shaped_username_is_stored_as_literal_data(self):
        user_name = "O'Reilly'); DROP TABLE Users; --"
        user_id = self.database.save_user(user_name, 0)

        self.assertEqual(
            self.database.get_user(user_name=user_name),
            {
                "userID": user_id,
                "userName": user_name,
                "timeZone": 0,
            },
        )
        table = self.database.connection.execute(
            "SELECT name FROM sqlite_master WHERE type = ? AND name = ?",
            ("table", "Users"),
        ).fetchone()
        self.assertEqual(table["name"], "Users")

    def test_database_remains_usable_after_failed_insert(self):
        self.database.save_user("Alex", -7)

        with self.assertRaises(sqlite3.IntegrityError):
            self.database.save_user("Alex", 8)

        user_id = self.database.save_user("Sam", 8)
        self.assertEqual(
            self.database.get_user(user_id=user_id)["userName"],
            "Sam",
        )

    def test_user_persists_after_reopening_temporary_database(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "users.db"
            database = database_module(db_path=db_path)
            try:
                user_id = database.save_user("Taylor", 2)
            finally:
                database.close()

            reopened_database = database_module(db_path=db_path)
            try:
                self.assertEqual(
                    reopened_database.get_user(user_id=user_id),
                    {
                        "userID": user_id,
                        "userName": "Taylor",
                        "timeZone": 2,
                    },
                )
            finally:
                reopened_database.close()


class TestAvailabilityCRUD(unittest.TestCase):
    def setUp(self):
        self.database = database_module(db_path=":memory:")

    def tearDown(self):
        self.database.close()

    def create_member(self, user_name="Alex", room_name="Game Night"):
        user_id = self.database.save_user(user_name, 0)
        room_id = self.database.save_room(room_name, "GAMENIGHT")
        self.database.add_room_member(user_id, room_id)
        return user_id, room_id

    def test_save_and_get_availability_uses_utc_iso_strings(self):
        user_id, room_id = self.create_member()

        availability_id = self.database.save_availability(
            user_id,
            room_id,
            "Monday",
            datetime(2026, 11, 30, 18, 0),
            datetime(2026, 11, 30, 20, 0),
        )

        self.assertEqual(
            self.database.get_availability(user_id, room_id),
            [{
                "availabilityId": availability_id,
                "userID": user_id,
                "roomId": room_id,
                "dayOfWeek": "Monday",
                "startTime": "2026-11-30T18:00:00+00:00",
                "endTime": "2026-11-30T20:00:00+00:00",
            }],
        )

    def test_get_available_times_groups_ranges_by_user_for_room(self):
        first_user_id, room_id = self.create_member()
        second_user_id = self.database.save_user("Sam", 0)
        self.database.add_room_member(second_user_id, room_id)
        self.database.save_availability(
            first_user_id,
            room_id,
            "Monday",
            "2026-11-30T18:00:00+00:00",
            "2026-11-30T20:00:00+00:00",
        )
        self.database.save_availability(
            second_user_id,
            room_id,
            "Monday",
            "2026-11-30T19:00:00+00:00",
            "2026-11-30T21:00:00+00:00",
        )

        self.assertEqual(
            self.database.get_available_times(room_id),
            {
                first_user_id: [
                    ("2026-11-30T18:00:00+00:00",
                     "2026-11-30T20:00:00+00:00"),
                ],
                second_user_id: [
                    ("2026-11-30T19:00:00+00:00",
                     "2026-11-30T21:00:00+00:00"),
                ],
            },
        )

    def test_availability_is_isolated_by_room(self):
        user_id, room_id = self.create_member()
        other_room_id = self.database.save_room("Board Games", "BOARD")
        self.database.add_room_member(user_id, other_room_id)
        self.database.save_availability(
            user_id,
            room_id,
            "Monday",
            "2026-11-30T18:00:00+00:00",
            "2026-11-30T19:00:00+00:00",
        )

        self.assertEqual(
            self.database.get_available_times(room_id),
            {
                user_id: [
                    ("2026-11-30T18:00:00+00:00",
                     "2026-11-30T19:00:00+00:00"),
                ],
            },
        )
        self.assertEqual(self.database.get_available_times(other_room_id), {})


class TestRoomCRUD(unittest.TestCase):
    def setUp(self):
        self.database = database_module(db_path=":memory:")

    def tearDown(self):
        self.database.close()

    def test_generated_room_ids_are_valid_unique_uuids(self):
        first_id = self.database.save_room("Friday Games", "FRIDAY1")
        second_id = self.database.save_room("Saturday Games", "SATURDAY1")

        uuid.UUID(first_id)
        uuid.UUID(second_id)
        self.assertNotEqual(first_id, second_id)
        self.assertEqual(
            self.database.get_room(room_id=first_id),
            {
                "roomId": first_id,
                "roomName": "Friday Games",
                "roomCode": "FRIDAY1",
            },
        )

    def test_explicit_room_id_is_preserved(self):
        room_id = self.database.save_room(
            "Game Night",
            "GAMENIGHT",
            room_id="room-custom",
        )

        self.assertEqual(room_id, "room-custom")
        self.assertEqual(
            self.database.get_room(room_code="GAMENIGHT"),
            {
                "roomId": "room-custom",
                "roomName": "Game Night",
                "roomCode": "GAMENIGHT",
            },
        )

    def test_get_room_returns_none_for_missing_room(self):
        self.assertIsNone(self.database.get_room(room_id="missing-room"))
        self.assertIsNone(self.database.get_room(room_code="MISSING"))

    def test_get_room_requires_exactly_one_lookup_argument(self):
        with self.assertRaises(ValueError):
            self.database.get_room()

        with self.assertRaises(ValueError):
            self.database.get_room(room_id="room-1", room_code="ROOM1")

    def test_room_code_lookup_is_case_insensitive(self):
        room_id = self.database.save_room("Game Night", "Play42")

        self.assertEqual(
            self.database.get_room(room_code="pLaY42"),
            {
                "roomId": room_id,
                "roomName": "Game Night",
                "roomCode": "Play42",
            },
        )

    def test_duplicate_room_ids_and_codes_are_rejected_without_overwriting(self):
        room_id = self.database.save_room(
            "Original Room",
            "ORIGINAL",
            room_id="room-original",
        )

        with self.assertRaises(sqlite3.IntegrityError):
            self.database.save_room(
                "Different Room",
                "DIFFERENT",
                room_id=room_id,
            )

        with self.assertRaises(sqlite3.IntegrityError):
            self.database.save_room(
                "Different Room",
                "ORIGINAL",
                room_id="room-different",
            )

        with self.assertRaises(sqlite3.IntegrityError):
            self.database.save_room(
                "Different Room",
                "original",
                room_id="room-case-duplicate",
            )

        self.assertEqual(
            self.database.get_room(room_id=room_id),
            {
                "roomId": room_id,
                "roomName": "Original Room",
                "roomCode": "ORIGINAL",
            },
        )

    def test_blank_room_names_and_codes_are_rejected(self):
        invalid_rooms = (
            ("", "ROOM1"),
            ("   ", "ROOM2"),
            ("Game Room", ""),
            ("Game Room", "   "),
        )

        for room_name, room_code in invalid_rooms:
            with self.subTest(room_name=room_name, room_code=room_code):
                with self.assertRaises(sqlite3.IntegrityError):
                    self.database.save_room(room_name, room_code)

    def test_empty_and_whitespace_room_ids_are_rejected(self):
        for room_id in ("", " ", "   "):
            with self.subTest(room_id=room_id):
                with self.assertRaises(ValueError):
                    self.database.save_room(
                        "Game Room",
                        f"ROOM-{len(room_id)}",
                        room_id=room_id,
                    )

    def test_sql_injection_shaped_room_values_are_literal_data(self):
        room_name = "Friday'); DROP TABLE Rooms; --"
        room_code = "PLAY'); DROP TABLE Rooms; --"
        room_id = self.database.save_room(room_name, room_code)

        self.assertEqual(
            self.database.get_room(room_id=room_id),
            {
                "roomId": room_id,
                "roomName": room_name,
                "roomCode": room_code,
            },
        )
        table = self.database.connection.execute(
            "SELECT name FROM sqlite_master WHERE type = ? AND name = ?",
            ("table", "Rooms"),
        ).fetchone()
        self.assertEqual(table["name"], "Rooms")

    def test_database_remains_usable_after_failed_room_insert(self):
        self.database.save_room("Original Room", "ORIGINAL")

        with self.assertRaises(sqlite3.IntegrityError):
            self.database.save_room("Duplicate Room", "ORIGINAL")

        room_id = self.database.save_room("Another Room", "ANOTHER")
        self.assertEqual(
            self.database.get_room(room_id=room_id)["roomName"],
            "Another Room",
        )

    def test_room_persists_after_reopening_temporary_database(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "rooms.db"
            database = database_module(db_path=db_path)
            try:
                room_id = database.save_room("Game Night", "GAMENIGHT")
            finally:
                database.close()

            reopened_database = database_module(db_path=db_path)
            try:
                self.assertEqual(
                    reopened_database.get_room(room_id=room_id),
                    {
                        "roomId": room_id,
                        "roomName": "Game Night",
                        "roomCode": "GAMENIGHT",
                    },
                )
            finally:
                reopened_database.close()


class TestRoomMembershipCRUD(unittest.TestCase):
    def setUp(self):
        self.database = database_module(db_path=":memory:")

    def tearDown(self):
        self.database.close()

    def create_user(self, user_name):
        return self.database.save_user(user_name, 0)

    def create_room(self, room_name, room_code):
        return self.database.save_room(room_name, room_code)

    def test_add_room_member_returns_true_and_member_data(self):
        user_id = self.create_user("Alex")
        room_id = self.create_room("Game Night", "GAMENIGHT")

        self.assertTrue(self.database.add_room_member(user_id, room_id))
        self.assertEqual(
            self.database.get_room_members(room_id),
            [{
                "userID": user_id,
                "userName": "Alex",
                "timeZone": 0,
            }],
        )

    def test_duplicate_membership_returns_false_without_adding_a_row(self):
        user_id = self.create_user("Alex")
        room_id = self.create_room("Game Night", "GAMENIGHT")

        self.assertTrue(self.database.add_room_member(user_id, room_id))
        self.assertFalse(self.database.add_room_member(user_id, room_id))
        self.assertEqual(len(self.database.get_room_members(room_id)), 1)

    def test_add_room_member_rejects_nonexistent_user(self):
        room_id = self.create_room("Game Night", "GAMENIGHT")

        with self.assertRaises(sqlite3.IntegrityError):
            self.database.add_room_member(999, room_id)

    def test_add_room_member_rejects_nonexistent_room(self):
        user_id = self.create_user("Alex")

        with self.assertRaises(sqlite3.IntegrityError):
            self.database.add_room_member(user_id, "missing-room")

    def test_room_members_are_isolated_and_ordered_by_user_id(self):
        first_user_id = self.create_user("Alex")
        second_user_id = self.create_user("Sam")
        third_user_id = self.create_user("Jordan")
        room_id = self.create_room("Game Night", "GAMENIGHT")
        other_room_id = self.create_room("Board Games", "BOARDGAMES")

        self.database.add_room_member(third_user_id, room_id)
        self.database.add_room_member(first_user_id, room_id)
        self.database.add_room_member(second_user_id, room_id)
        self.database.add_room_member(first_user_id, other_room_id)

        self.assertEqual(
            self.database.get_room_members(room_id),
            [
                {
                    "userID": first_user_id,
                    "userName": "Alex",
                    "timeZone": 0,
                },
                {
                    "userID": second_user_id,
                    "userName": "Sam",
                    "timeZone": 0,
                },
                {
                    "userID": third_user_id,
                    "userName": "Jordan",
                    "timeZone": 0,
                },
            ],
        )

    def test_get_room_members_returns_empty_list_for_empty_room(self):
        room_id = self.create_room("Game Night", "GAMENIGHT")

        self.assertEqual(self.database.get_room_members(room_id), [])

    def test_is_room_member_returns_true_or_false(self):
        member_id = self.create_user("Alex")
        nonmember_id = self.create_user("Sam")
        room_id = self.create_room("Game Night", "GAMENIGHT")
        self.database.add_room_member(member_id, room_id)

        self.assertTrue(self.database.is_room_member(member_id, room_id))
        self.assertFalse(self.database.is_room_member(nonmember_id, room_id))
        self.assertFalse(self.database.is_room_member(member_id, "other-room"))

    def test_same_user_can_join_multiple_rooms(self):
        user_id = self.create_user("Alex")
        first_room_id = self.create_room("Game Night", "GAMENIGHT")
        second_room_id = self.create_room("Board Games", "BOARDGAMES")

        self.assertTrue(self.database.add_room_member(user_id, first_room_id))
        self.assertTrue(self.database.add_room_member(user_id, second_room_id))
        self.assertTrue(self.database.is_room_member(user_id, first_room_id))
        self.assertTrue(self.database.is_room_member(user_id, second_room_id))

    def test_database_remains_usable_after_failed_foreign_key_insert(self):
        user_id = self.create_user("Alex")
        room_id = self.create_room("Game Night", "GAMENIGHT")

        with self.assertRaises(sqlite3.IntegrityError):
            self.database.add_room_member(999, room_id)

        self.assertTrue(self.database.add_room_member(user_id, room_id))
        self.assertTrue(self.database.is_room_member(user_id, room_id))

    def test_membership_persists_after_reopening_temporary_database(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "memberships.db"
            database = database_module(db_path=db_path)
            try:
                user_id = database.save_user("Alex", 0)
                room_id = database.save_room("Game Night", "GAMENIGHT")
                database.add_room_member(user_id, room_id)
            finally:
                database.close()

            reopened_database = database_module(db_path=db_path)
            try:
                self.assertEqual(
                    reopened_database.get_room_members(room_id),
                    [{
                        "userID": user_id,
                        "userName": "Alex",
                        "timeZone": 0,
                    }],
                )
                self.assertTrue(
                    reopened_database.is_room_member(user_id, room_id)
                )
            finally:
                reopened_database.close()


if __name__ == "__main__":
    unittest.main()
