import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent / "freeplay.db"


def get_connection(db_path=DB_PATH):
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database(connection):
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS Users (
            userID INTEGER PRIMARY KEY,
            userName TEXT NOT NULL COLLATE NOCASE UNIQUE
                CHECK (length(trim(userName)) > 0),
            timeZone INTEGER NOT NULL
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS Rooms (
            roomId TEXT PRIMARY KEY NOT NULL,
            roomName TEXT NOT NULL
                CHECK (length(trim(roomName)) > 0),
            roomCode TEXT NOT NULL COLLATE NOCASE UNIQUE
                CHECK (length(trim(roomCode)) > 0)
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS RoomMembers (
            userID INTEGER NOT NULL,
            roomId TEXT NOT NULL,
            PRIMARY KEY (userID, roomId),
            FOREIGN KEY (userID) REFERENCES Users(userID),
            FOREIGN KEY (roomId) REFERENCES Rooms(roomId)
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS Availability (
            availabilityId INTEGER PRIMARY KEY,
            userID INTEGER NOT NULL,
            roomId TEXT NOT NULL,
            dayOfWeek TEXT NOT NULL
                CHECK (length(trim(dayOfWeek)) > 0),
            startTime TEXT NOT NULL
                CHECK (length(trim(startTime)) > 0),
            endTime TEXT NOT NULL
                CHECK (length(trim(endTime)) > 0),
            CHECK (startTime < endTime),
            FOREIGN KEY (userID, roomId)
                REFERENCES RoomMembers(userID, roomId)
        )
        """
    )
    connection.commit()


class Database:
    def __init__(self, db_path=DB_PATH):
        self.connection = get_connection(db_path)
        initialize_database(self.connection)

    @staticmethod
    def get_connection(db_path=DB_PATH):
        return get_connection(db_path)

    @staticmethod
    def initialize_database(connection):
        initialize_database(connection)

    def get_user(self, user_id=None, *, user_name=None):
        if (user_id is None) == (user_name is None):
            raise ValueError("Provide exactly one of user_id or user_name.")

        if user_id is not None:
            row = self.connection.execute(
                "SELECT userID, userName, timeZone FROM Users "
                "WHERE userID = ?",
                (user_id,),
            ).fetchone()
        else:
            row = self.connection.execute(
                "SELECT userID, userName, timeZone FROM Users "
                "WHERE userName = ?",
                (user_name,),
            ).fetchone()

        if row is None:
            return None

        return {
            "userID": row["userID"],
            "userName": row["userName"],
            "timeZone": row["timeZone"],
        }

    def save_user(self, user_name, time_zone):
        try:
            cursor = self.connection.execute(
                "INSERT INTO Users (userName, timeZone) VALUES (?, ?)",
                (user_name, time_zone),
            )
            self.connection.commit()
        except sqlite3.Error:
            self.connection.rollback()
            raise

        return cursor.lastrowid

    def get_room(self, room_id=None, *, room_code=None):
        if (room_id is None) == (room_code is None):
            raise ValueError("Provide exactly one of room_id or room_code.")

        if room_id is not None:
            row = self.connection.execute(
                "SELECT roomId, roomName, roomCode FROM Rooms "
                "WHERE roomId = ?",
                (room_id,),
            ).fetchone()
        else:
            row = self.connection.execute(
                "SELECT roomId, roomName, roomCode FROM Rooms "
                "WHERE roomCode = ?",
                (room_code,),
            ).fetchone()

        if row is None:
            return None

        return {
            "roomId": row["roomId"],
            "roomName": row["roomName"],
            "roomCode": row["roomCode"],
        }

    def save_room(self, room_name, room_code, *, room_id=None):
        if room_id is None:
            room_id = str(uuid.uuid4())
        elif not room_id.strip():
            raise ValueError("room_id cannot be empty or whitespace.")

        try:
            self.connection.execute(
                "INSERT INTO Rooms (roomId, roomName, roomCode) "
                "VALUES (?, ?, ?)",
                (room_id, room_name, room_code),
            )
            self.connection.commit()
        except sqlite3.Error:
            self.connection.rollback()
            raise

        return room_id

    def add_room_member(self, user_id, room_id):
        try:
            cursor = self.connection.execute(
                "INSERT INTO RoomMembers (userID, roomId) VALUES (?, ?) "
                "ON CONFLICT(userID, roomId) DO NOTHING",
                (user_id, room_id),
            )
            self.connection.commit()
        except sqlite3.Error:
            self.connection.rollback()
            raise

        return cursor.rowcount == 1

    def get_room_members(self, room_id):
        rows = self.connection.execute(
            "SELECT Users.userID, Users.userName, Users.timeZone "
            "FROM RoomMembers "
            "JOIN Users ON RoomMembers.userID = Users.userID "
            "WHERE RoomMembers.roomId = ? "
            "ORDER BY Users.userID",
            (room_id,),
        ).fetchall()

        return [
            {
                "userID": row["userID"],
                "userName": row["userName"],
                "timeZone": row["timeZone"],
            }
            for row in rows
        ]

    def is_room_member(self, user_id, room_id):
        row = self.connection.execute(
            "SELECT 1 FROM RoomMembers WHERE userID = ? AND roomId = ?",
            (user_id, room_id),
        ).fetchone()

        return row is not None

    @staticmethod
    def _normalize_utc(value):
        if isinstance(value, datetime):
            parsed = value
        elif isinstance(value, str):
            if not value.strip():
                raise ValueError("Availability times cannot be empty.")
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        else:
            raise TypeError("Availability times must be datetime objects or ISO 8601 strings.")

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        else:
            parsed = parsed.astimezone(timezone.utc)

        return parsed.isoformat(timespec="seconds")

    def save_availability(
        self,
        user_id,
        room_id,
        day_of_week,
        start_time,
        end_time,
    ):
        weekdays = {
            "Monday", "Tuesday", "Wednesday", "Thursday",
            "Friday", "Saturday", "Sunday",
        }

        if start_time is None or end_time is None:
            raise ValueError("Start and end times are required.")

        start_text = self._normalize_utc(start_time)
        end_text = self._normalize_utc(end_time)
        if start_text >= end_text:
            raise ValueError("Availability end time must follow start time.")
        if day_of_week is None:
            start_datetime = datetime.fromisoformat(start_text)
            day_of_week = start_datetime.strftime("%A")
        elif isinstance(day_of_week, str):
            day_of_week = day_of_week.strip().title()
        else:
            raise ValueError("day_of_week must be a string.")
        if day_of_week not in weekdays:
            raise ValueError("day_of_week is invalid.")

        try:
            cursor = self.connection.execute(
                "INSERT INTO Availability "
                "(userID, roomId, dayOfWeek, startTime, endTime) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, room_id, day_of_week, start_text, end_text),
            )
            self.connection.commit()
        except sqlite3.Error:
            self.connection.rollback()
            raise

        return cursor.lastrowid

    def get_availability(self, user_id, room_id):
        rows = self.connection.execute(
            "SELECT availabilityId, userID, roomId, dayOfWeek, "
            "startTime, endTime "
            "FROM Availability "
            "WHERE userID = ? AND roomId = ? "
            "ORDER BY startTime, availabilityId",
            (user_id, room_id),
        ).fetchall()

        return [
            {
                "availabilityId": row["availabilityId"],
                "userID": row["userID"],
                "roomId": row["roomId"],
                "dayOfWeek": row["dayOfWeek"],
                "startTime": row["startTime"],
                "endTime": row["endTime"],
            }
            for row in rows
        ]

    def get_available_times(self, room_id):
        rows = self.connection.execute(
            "SELECT userID, startTime, endTime "
            "FROM Availability "
            "WHERE roomId = ? "
            "ORDER BY userID, startTime, availabilityId",
            (room_id,),
        ).fetchall()

        available_times = {}
        for row in rows:
            available_times.setdefault(row["userID"], []).append(
                (row["startTime"], row["endTime"])
            )

        return available_times

    def close(self):
        self.connection.close()
