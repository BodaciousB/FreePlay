import os
import tempfile
import unittest
from html.parser import HTMLParser
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from flask import Flask

from Database.Database import Database
from FreePlayUI.FreePlayUI import create_app


class LoginPageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.has_username_input = False
        self.has_submit_button = False

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)

        if tag == "input" and attributes.get("name") == "username":
            self.has_username_input = True

        if tag == "button" and attributes.get("type") == "submit":
            self.has_submit_button = True
        elif tag == "input" and attributes.get("type") == "submit":
            self.has_submit_button = True


class FakeUser:
    def __init__(self, userID, userName):
        self.userID = userID
        self.userName = userName


class FakeRoom:
    def __init__(self, roomId, roomName, roomCode):
        self.roomId = roomId
        self.roomName = roomName
        self.roomCode = roomCode
        self.members = []

    def calculateBestTime(self):
        return FakeMatchResult()

    def getPlayersWithoutAvailability(self):
        return []


class FakeMatchResult:
    best_start_time = None
    best_end_time = None
    available_player_count = 0

    def get_best_time(self):
        return ""

    def get_available_player_count(self):
        return 0


class FakeCalendarService:
    """Test-only stand-in; this does not verify database behavior."""

    def __init__(self):
        self.user_names = []
        self.room_creation_calls = []
        self.room_join_calls = []
        self.room_lookup_calls = []
        self.created_rooms = []
        self.rooms = {}
        self.members = {}

    def getOrCreateUser(self, userName):
        self.user_names.append(userName)
        return FakeUser(42, userName)

    def addRoom(self, room, memberIDs=()):
        self.rooms[room.roomCode.casefold()] = room
        self.members.setdefault(room.roomId, set()).update(memberIDs)

    def createRoom(self, userID, roomName):
        self.room_creation_calls.append((userID, roomName))
        room_number = len(self.rooms) + 1
        room = FakeRoom(
            f"room-{room_number}",
            roomName,
            f"ROOM{room_number}",
        )
        self.created_rooms.append(room)
        self.addRoom(room, (userID,))
        return room

    def joinRoom(self, userID, roomCode):
        self.room_join_calls.append((userID, roomCode))
        room = self.rooms.get(roomCode.casefold())
        if room is None:
            return None

        self.members.setdefault(room.roomId, set()).add(userID)
        return room

    def getRoomForMember(self, userID, roomCode):
        self.room_lookup_calls.append((userID, roomCode))
        room = self.rooms.get(roomCode.casefold())
        if room is None or userID not in self.members.get(room.roomId, set()):
            return None

        return room


class TestFreePlayUI(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def test_create_app_returns_flask_application(self):
        self.assertIsInstance(self.app, Flask)

    def test_home_page_returns_success(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)

    def test_home_page_displays_freeplay(self):
        response = self.client.get("/")

        self.assertIn(b"FreePlay", response.data)

    def test_login_page_has_username_input_and_submit_button(self):
        response = self.client.get("/")
        parser = LoginPageParser()
        parser.feed(response.get_data(as_text=True))

        self.assertTrue(parser.has_username_input)
        self.assertTrue(parser.has_submit_button)

    def make_test_client(self, calendar_service=None, secret_key="test-only-key"):
        app = create_app(
            calendar_service=calendar_service,
            secret_key=secret_key,
        )
        app.config["TESTING"] = True
        return app, app.test_client()

    def make_authenticated_client(
        self,
        calendar_service=None,
        userID=42,
        userName="Alex",
    ):
        app, client = self.make_test_client(calendar_service)
        with client.session_transaction() as session:
            session["userID"] = userID
            session["userName"] = userName

        return app, client

    def test_empty_username_is_rejected(self):
        response = self.client.post("/", data={"username": ""})

        self.assertEqual(response.status_code, 400)
        self.assertIn(b"username", response.data.lower())

    def test_whitespace_only_username_is_rejected(self):
        response = self.client.post("/", data={"username": "   \t "})

        self.assertEqual(response.status_code, 400)
        self.assertIn(b"username", response.data.lower())

    def test_valid_username_is_stripped_before_service_call(self):
        calendar_service = FakeCalendarService()
        _, client = self.make_test_client(calendar_service)

        client.post("/", data={"username": "  Alex  "})

        self.assertEqual(calendar_service.user_names, ["Alex"])

    def test_successful_login_stores_user_and_redirects_to_rooms(self):
        calendar_service = FakeCalendarService()
        _, client = self.make_test_client(calendar_service)

        response = client.post("/", data={"username": "Alex"})

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/rooms")
        with client.session_transaction() as session:
            self.assertEqual(session["userID"], 42)
            self.assertEqual(session["userName"], "Alex")

    def test_logout_clears_session_and_redirects_home(self):
        _, client = self.make_authenticated_client(FakeCalendarService())

        response = client.post("/logout")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/")
        self.assertEqual(client.get("/rooms").location, "/")

    def test_unauthenticated_user_is_redirected_from_rooms(self):
        _, client = self.make_test_client()

        response = client.get("/rooms")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/")

    def test_authenticated_user_can_view_rooms_with_username(self):
        _, client = self.make_test_client()
        with client.session_transaction() as session:
            session["userID"] = 42
            session["userName"] = "Alex"

        response = client.get("/rooms")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Alex", response.data)

    def test_incomplete_session_is_rejected(self):
        _, client = self.make_test_client()
        with client.session_transaction() as session:
            session["userID"] = 42

        response = client.get("/rooms")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/")

    def test_login_without_service_shows_error_without_creating_session(self):
        _, client = self.make_test_client()

        response = client.post("/", data={"username": "Alex"})

        self.assertEqual(response.status_code, 503)
        self.assertIn(b"service", response.data.lower())
        with client.session_transaction() as session:
            self.assertEqual(dict(session), {})

    def test_login_without_secret_key_is_rejected_before_service_call(self):
        calendar_service = FakeCalendarService()
        with patch.dict(os.environ, {}, clear=True):
            _, client = self.make_test_client(
                calendar_service,
                secret_key=None,
            )
            response = client.post("/", data={"username": "Alex"})

        self.assertEqual(response.status_code, 503)
        self.assertEqual(calendar_service.user_names, [])
        self.assertNotIn("Set-Cookie", response.headers)

    def test_explicit_secret_key_is_used(self):
        with patch.dict(
            os.environ,
            {"FREEPLAY_SECRET_KEY": "environment-test-key"},
            clear=True,
        ):
            app, _ = self.make_test_client(
                FakeCalendarService(),
                secret_key="explicit-test-key",
            )

        self.assertEqual(app.config["SECRET_KEY"], "explicit-test-key")

    def test_environment_secret_key_is_used_as_fallback(self):
        with patch.dict(
            os.environ,
            {"FREEPLAY_SECRET_KEY": "environment-test-key"},
            clear=True,
        ):
            app, _ = self.make_test_client(
                FakeCalendarService(),
                secret_key=None,
            )

        self.assertEqual(
            app.config["SECRET_KEY"],
            "environment-test-key",
        )

    def test_rooms_page_contains_create_and_join_forms(self):
        _, client = self.make_authenticated_client(FakeCalendarService())

        response = client.get("/rooms")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Create Room", response.data)
        self.assertIn(b'name="room_name"', response.data)
        self.assertIn(b'form action="/rooms/create"', response.data)
        self.assertIn(b"Join Room", response.data)
        self.assertIn(b'name="room_code"', response.data)
        self.assertIn(b'form action="/rooms/join"', response.data)

    def test_unauthenticated_users_cannot_create_join_or_view_rooms(self):
        _, client = self.make_test_client(FakeCalendarService())
        requests = (
            ("POST", "/rooms/create", {"room_name": "Game Night"}),
            ("POST", "/rooms/join", {"room_code": "ROOM1"}),
            ("GET", "/rooms/ROOM1", None),
        )

        for method, path, data in requests:
            with self.subTest(method=method, path=path):
                if method == "POST":
                    response = client.post(path, data=data)
                else:
                    response = client.get(path)

                self.assertEqual(response.status_code, 302)
                self.assertEqual(response.location, "/")

    def test_empty_or_whitespace_room_names_are_rejected(self):
        calendar_service = FakeCalendarService()
        _, client = self.make_authenticated_client(calendar_service)

        for room_name in ("", "   \t "):
            with self.subTest(room_name=room_name):
                response = client.post(
                    "/rooms/create",
                    data={"room_name": room_name},
                )

                self.assertEqual(response.status_code, 400)
                self.assertIn(b"room name", response.data.lower())

        self.assertEqual(calendar_service.room_creation_calls, [])

    def test_empty_or_whitespace_room_codes_are_rejected(self):
        calendar_service = FakeCalendarService()
        _, client = self.make_authenticated_client(calendar_service)

        for room_code in ("", "   \t "):
            with self.subTest(room_code=room_code):
                response = client.post(
                    "/rooms/join",
                    data={"room_code": room_code},
                )

                self.assertEqual(response.status_code, 400)
                self.assertIn(b"room code", response.data.lower())

        self.assertEqual(calendar_service.room_join_calls, [])

    def test_room_creation_passes_session_user_and_trimmed_name(self):
        calendar_service = FakeCalendarService()
        _, client = self.make_authenticated_client(calendar_service)

        client.post(
            "/rooms/create",
            data={"room_name": "  Game Night  "},
        )

        self.assertEqual(
            calendar_service.room_creation_calls,
            [(42, "Game Night")],
        )

    def test_room_creation_redirects_using_returned_room_code(self):
        calendar_service = FakeCalendarService()
        _, client = self.make_authenticated_client(calendar_service)

        response = client.post(
            "/rooms/create",
            data={"room_name": "Game Night"},
        )

        self.assertEqual(response.status_code, 302)
        room = calendar_service.created_rooms[0]
        self.assertEqual(response.location, f"/rooms/{room.roomCode}")

    def test_room_joining_passes_session_user_and_trimmed_code(self):
        calendar_service = FakeCalendarService()
        room = FakeRoom("room-7", "Friday Games", "JOIN42")
        calendar_service.addRoom(room, (7,))
        _, client = self.make_authenticated_client(calendar_service)

        client.post(
            "/rooms/join",
            data={"room_code": "  join42  "},
        )

        self.assertEqual(
            calendar_service.room_join_calls,
            [(42, "join42")],
        )

    def test_room_joining_redirects_using_returned_room_code(self):
        calendar_service = FakeCalendarService()
        room = FakeRoom("room-7", "Friday Games", "JOIN42")
        calendar_service.addRoom(room, (7,))
        _, client = self.make_authenticated_client(calendar_service)

        response = client.post(
            "/rooms/join",
            data={"room_code": "JOIN42"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, f"/rooms/{room.roomCode}")

    def test_unknown_room_code_returns_clear_not_found_message(self):
        calendar_service = FakeCalendarService()
        _, client = self.make_authenticated_client(calendar_service)

        response = client.post(
            "/rooms/join",
            data={"room_code": "UNKNOWN"},
        )

        self.assertEqual(response.status_code, 404)
        self.assertIn(b"room", response.data.lower())
        self.assertIn(b"not found", response.data.lower())

    def test_repeated_joining_does_not_duplicate_fake_membership(self):
        calendar_service = FakeCalendarService()
        room = FakeRoom("room-7", "Friday Games", "JOIN42")
        calendar_service.addRoom(room, (7,))
        _, client = self.make_authenticated_client(calendar_service)

        first_response = client.post(
            "/rooms/join",
            data={"room_code": "JOIN42"},
        )
        second_response = client.post(
            "/rooms/join",
            data={"room_code": "JOIN42"},
        )

        self.assertEqual(first_response.status_code, 302)
        self.assertEqual(second_response.status_code, 302)
        self.assertEqual(calendar_service.members[room.roomId], {7, 42})

    def test_room_member_can_view_room_name_and_code(self):
        calendar_service = FakeCalendarService()
        room = FakeRoom("room-7", "Friday Games", "JOIN42")
        calendar_service.addRoom(room, (42,))
        _, client = self.make_authenticated_client(calendar_service)

        response = client.get("/rooms/JOIN42")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Friday Games", response.data)
        self.assertIn(b"JOIN42", response.data)

    def test_nonmember_cannot_view_room_details(self):
        calendar_service = FakeCalendarService()
        room = FakeRoom("room-7", "Private Games", "PRIVATE7")
        calendar_service.addRoom(room, (7,))
        _, client = self.make_authenticated_client(calendar_service)

        response = client.get("/rooms/PRIVATE7")

        self.assertEqual(response.status_code, 404)
        self.assertNotIn(b"Private Games", response.data)
        self.assertEqual(
            calendar_service.room_lookup_calls,
            [(42, "PRIVATE7")],
        )

    def test_authenticated_room_requests_without_service_return_503(self):
        _, client = self.make_authenticated_client()
        requests = (
            ("POST", "/rooms/create", {"room_name": "Game Night"}),
            ("POST", "/rooms/join", {"room_code": "ROOM1"}),
            ("GET", "/rooms/ROOM1", None),
        )

        for method, path, data in requests:
            with self.subTest(method=method, path=path):
                if method == "POST":
                    response = client.post(path, data=data)
                else:
                    response = client.get(path)

                self.assertEqual(response.status_code, 503)


class TestFreePlayUIIntegration(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.database_path = Path(self.temp_dir.name) / "freeplay.db"
        self.app = create_app(secret_key="test-secret")
        self.app.config.update(
            TESTING=True,
            DATABASE_PATH=self.database_path,
        )
        self.first_client = self.app.test_client()
        self.second_client = self.app.test_client()

    @staticmethod
    def availability_form(start_time, end_time, timezone_offset=300):
        return {
            "start_time": start_time.isoformat(timespec="minutes"),
            "end_time": end_time.isoformat(timespec="minutes"),
            "start_timezone_offset": str(timezone_offset),
            "end_timezone_offset": str(timezone_offset),
        }

    def test_real_login_join_availability_and_matching_flow(self):
        self.first_client.post("/", data={"username": "Alex"})
        room_response = self.first_client.post(
            "/rooms/create",
            data={"room_name": "Game Night"},
        )
        self.assertEqual(room_response.status_code, 302)
        room_url = room_response.location
        room_code = room_url.rsplit("/", 1)[1]

        self.second_client.post("/", data={"username": "Sam"})
        join_response = self.second_client.post(
            "/rooms/join",
            data={"room_code": room_code},
        )
        self.assertEqual(join_response.status_code, 302)

        room_page = self.first_client.get(room_url)
        self.assertIn(b"No availability has been entered yet", room_page.data)

        local_now = datetime.now(timezone.utc) - timedelta(hours=5)
        first_start = (
            local_now.replace(
                hour=18,
                minute=0,
                second=0,
                microsecond=0,
                tzinfo=None,
            )
            + timedelta(days=1)
        )
        first_end = first_start + timedelta(hours=2)
        second_start = first_start + timedelta(hours=1)
        second_end = second_start + timedelta(hours=2)

        first_save = self.first_client.post(
            f"{room_url}/availability",
            data=self.availability_form(first_start, first_end),
        )
        self.assertEqual(first_save.status_code, 302)

        room_page = self.first_client.get(room_url)
        self.assertIn(b"Alex", room_page.data)
        self.assertIn(b"Sam", room_page.data)
        self.assertIn(b"Missing availability", room_page.data)
        self.assertIn(b"Has not entered availability", room_page.data)

        second_save = self.second_client.post(
            f"{room_url}/availability",
            data=self.availability_form(second_start, second_end),
        )
        self.assertEqual(second_save.status_code, 302)

        room_page = self.first_client.get(room_url)
        self.assertIn(b"2 players available", room_page.data)
        self.assertIn(b"Best start", room_page.data)
        self.assertIn(b"Best end", room_page.data)
        self.assertIn(
            b"All room members have entered availability",
            room_page.data,
        )

        database = Database(db_path=self.database_path)
        try:
            room = database.get_room(room_code=room_code)
            availability = database.get_availability(
                database.get_user(user_name="Alex")["userID"],
                room["roomId"],
            )[0]
            expected_start = (
                first_start + timedelta(hours=5)
            ).replace(tzinfo=timezone.utc).isoformat(timespec="seconds")
            self.assertEqual(availability["startTime"], expected_start)
        finally:
            database.close()

    def test_exception_flow_closes_request_scoped_database(self):
        close_database = Database.close
        with (
            patch.object(
                Database,
                "get_user",
                side_effect=RuntimeError("database failure"),
            ),
            patch.object(
                Database,
                "close",
                autospec=True,
                side_effect=lambda database: close_database(database),
            ) as close,
        ):
            with self.assertRaisesRegex(RuntimeError, "database failure"):
                self.first_client.post("/", data={"username": "Alex"})

        close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
