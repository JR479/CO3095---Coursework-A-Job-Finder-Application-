"""US23 - random testing."""
import json
import random
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from jobfinder.applications import refresh_application_draft

TODAY = "2026-12-14"
MISSING = "Error: that draft does not exist"
LOCKED = "Error: this application has already been submitted"
CONFLICT = "Error: the draft was changed after you opened it"
NO_PROFILE = "Error: your profile could not be found"
SAVE_FAILED = "Error: the refreshed draft could not be saved"
CHANGED = "the vacancy has changed, so check its details"
EXPIRED = "the deadline has passed, so it cannot be submitted"
CLOSED = "the vacancy is not open for applications"
REMOVED = "the vacancy has been removed, so it cannot be submitted"


def invalid(item):
    return "Error: choose update or keep for your " + item


class DraftFixture(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.data = self.root / "data.json"

    def inputs(self, status="draft", profile_rev=2, cv_version=1,
               vacancy_rev=3, publish="2026-12-13", deadline="2026-12-15",
               advert="published"):
        draft = {"id": "A1", "status": status, "revision": 4,
                 "profile_revision": 2, "vacancy_revision": 3,
                 "vacancy_title": "Analyst", "cover_letter": "My own letter",
                 "name": "Sam", "email": "sam@example.com", "phone": "123",
                 "postcode": "LE1 1AA", "cv": {"label": "Old", "version": 1}}
        profile = {"name": "Sam Taylor", "email": "taylor@example.com",
                   "phone": "456", "postcode": "LE2 2BB", "revision": profile_rev,
                   "cv": {"label": "New", "version": cv_version}}
        vacancy = {"title": "Analyst" if vacancy_rev == 3 else "Senior Analyst",
                   "revision": vacancy_rev, "status": advert, "publish_date": publish,
                   "deadline": deadline}
        return ({} if status == "missing" else draft,
                {} if profile_rev is None else profile,
                {} if advert == "removed" else vacancy)

    def check(self, notes=(), error=None, choices=None, started=4, save_ok=True,
              updates=(), can_submit=True, inputs=None, today=TODAY,
              function=refresh_application_draft, **changes):
        draft, profile, vacancy = self.inputs(**changes) if inputs is None else inputs
        choices = {} if choices is None else choices
        expected, other = deepcopy((draft, (profile, vacancy, choices)))
        stored = {"applications": [{"id": "A9"}, deepcopy(draft)], "other": [1]}
        self.data.write_text(json.dumps(stored), encoding="utf-8")
        # Use a missing folder to exercise a real write failure.
        target = self.data if save_ok else self.root / "absent" / "data.json"
        with patch("jobfinder.DATA_FILE", str(target)):
            result = function(draft, started, profile, vacancy, choices, today)
        if error is None:
            message = "Draft refreshed." + (" " + "; ".join(notes) if notes else "")
            expected.update(revision=5, can_submit=can_submit)
            if "profile" in updates:
                for field in ("name", "email", "phone", "postcode"):
                    if field in profile:
                        expected[field] = profile[field]
                expected["profile_revision"] = profile["revision"]
            if "cv" in updates:
                expected["cv"] = profile.get("cv", {})
                self.assertIsNot(draft["cv"], profile.get("cv"))
            if vacancy:
                expected["vacancy_title"] = vacancy.get("title", "Analyst")
                expected["vacancy_revision"] = vacancy.get("revision", 1)
            stored["applications"][1] = expected
        else:
            message = error
        self.assertEqual(result, message)
        self.assertEqual(draft, expected)
        self.assertEqual((profile, vacancy, choices), other)
        self.assertEqual(json.loads(self.data.read_text(encoding="utf-8")), stored)
        return result


class TestRefreshApplicationDraftRandomTesting(DraftFixture):
    def setUp(self):
        super().setUp()
        self.rng = random.Random(23479)

    def test_RT01_random_choices(self):
        for trial in range(40):
            choices = {k: self.rng.choice(["keep", "update"]) for k in ("profile", "cv")}
            notes = [key + ": " + value for key, value in choices.items()]
            updates = [k for k in choices if choices[k] == "update"]
            with self.subTest(trial=trial, choices=choices):
                self.check(notes, choices=choices, updates=updates,
                           profile_rev=self.rng.randint(3, 50), cv_version=2)

    def test_RT02_random_deadlines(self):
        for trial in range(45):
            day = self.rng.randint(1, 31)
            with self.subTest(trial=trial, day=day):
                self.check((EXPIRED,) if day < 14 else (), deadline=f"2026-12-{day:02}",
                           can_submit=day >= 14)

    def test_RT03_random_revision_conflicts(self):
        for trial in range(40):
            started = self.rng.randint(1, 10)
            with self.subTest(trial=trial, started=started):
                self.check(started=started, error=None if started == 4 else CONFLICT)

    def test_RT04_random_failed_saves(self):
        for trial in range(30):
            args = self.inputs(profile_rev=3, cv_version=2)
            args[0]["cover_letter"] = "A" * self.rng.randint(1, 2000)
            choices = {k: self.rng.choice(["keep", "update"]) for k in ("profile", "cv")}
            with self.subTest(trial=trial, choices=choices):
                self.check(error=SAVE_FAILED, inputs=args, choices=choices, save_ok=False)


if __name__ == "__main__":
    unittest.main()
