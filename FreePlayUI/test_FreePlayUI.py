import unittest
from html.parser import HTMLParser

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


if __name__ == "__main__":
    unittest.main()
