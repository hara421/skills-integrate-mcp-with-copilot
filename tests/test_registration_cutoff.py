import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder

from src import app


class RegistrationCutoffTests(unittest.TestCase):
    def setUp(self):
        self.participants = {
            name: activity["participants"][:]
            for name, activity in app.activities.items()
        }

    def tearDown(self):
        for name, participants in self.participants.items():
            app.activities[name]["participants"][:] = participants

    def test_cutoff_is_timezone_aware_and_exposed(self):
        cutoff = app.activities["GitHub Skills"]["registration_closes_at"]
        self.assertEqual(cutoff, datetime(2026, 12, 19, tzinfo=timezone.utc))
        self.assertEqual(
            jsonable_encoder(app.get_activities())["GitHub Skills"]["registration_closes_at"],
            "2026-12-19T00:00:00+00:00",
        )

    def test_signup_before_cutoff(self):
        cutoff = app.activities["GitHub Skills"]["registration_closes_at"]
        with patch.object(app, "datetime", wraps=datetime) as clock:
            clock.now.return_value = cutoff - timedelta(microseconds=1)
            app.signup_for_activity("GitHub Skills", "student@example.com")
        self.assertIn("student@example.com", app.activities["GitHub Skills"]["participants"])

    def test_signup_at_or_after_cutoff_is_rejected(self):
        cutoff = app.activities["GitHub Skills"]["registration_closes_at"]
        for now in (cutoff, cutoff + timedelta(seconds=1)):
            with self.subTest(now=now), patch.object(app, "datetime", wraps=datetime) as clock:
                clock.now.return_value = now
                with self.assertRaises(HTTPException) as error:
                    app.signup_for_activity("GitHub Skills", "student@example.com")
                self.assertEqual(error.exception.status_code, 400)
                self.assertEqual(error.exception.detail, "Registration is closed")
                self.assertNotIn("student@example.com", app.activities["GitHub Skills"]["participants"])

    def test_activity_without_cutoff_is_unaffected(self):
        with patch.object(app, "datetime", wraps=datetime) as clock:
            clock.now.return_value = datetime(2027, 1, 1, tzinfo=timezone.utc)
            app.signup_for_activity("Chess Club", "student@example.com")
        self.assertIn("student@example.com", app.activities["Chess Club"]["participants"])


if __name__ == "__main__":
    unittest.main()
