import sqlite3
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
