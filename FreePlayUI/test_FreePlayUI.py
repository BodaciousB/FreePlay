import os
import unittest
from html.parser import HTMLParser
from unittest.mock import patch

from flask import Flask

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


class FakeCalendarService:
    def __init__(self):
        self.user_names = []

    def getOrCreateUser(self, userName):
        self.user_names.append(userName)
        return FakeUser(42, userName)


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


if __name__ == "__main__":
    unittest.main()
