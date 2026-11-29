import sqlite3
import unittest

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


if __name__ == "__main__":
    unittest.main()
