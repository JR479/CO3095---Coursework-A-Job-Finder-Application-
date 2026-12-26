"""US21 - random testing.
Test layout follows the shared unittest structure used for the other stories.
"""
import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from jobfinder.applications import start_application

TODAY = "2026-12-14"
MISSING_VACANCY = "Error: that vacancy does not exist"
UNPUBLISHED = "Error: that vacancy is not published"
FUTURE = "Error: applications do not open until 2026-12-15"
EXPIRED = "Error: the deadline for this vacancy has passed"
NO_PROFILE = "Error: your profile could not be found"
SAVE_FAILED = "Error: the draft could not be saved"
NO_CV = "No CV is available to attach"
MISSING_NAME = "Missing from your profile: name"
MISSING_ALL = "Missing from your profile: name, phone, postcode"


def record(status, identifier="A1", user_id="U1", vacancy_id="V1"):
    return {"id": identifier, "user_id": user_id, "vacancy_id": vacancy_id,
            "status": status}


class DraftFixture(unittest.TestCase):
    def setUp(self):
        # Keep test applications and CVs away from the actual project data.
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.cv = self.root / "cv.txt"
        self.cv.write_text("Example CV", encoding="utf-8")
        self.data = self.root / "data.json"

    def inputs(self, status="published", publish="2026-12-13",
               deadline="2026-12-15", previous=None, profile="complete",
               cv="available", records=None):
        user = {"id": "U1", "email": "test@example.com"}
        vacancy = {"id": "V1", "title": "Data Analyst", "status": status,
                   "publish_date": publish, "organisation_id": "O1",
                   "revision": 3}
        if deadline is not None:
            vacancy["deadline"] = deadline
        if status == "missing":
            vacancy = {}
        details = {"name": "Sam Taylor", "phone": "07123456789",
                   "postcode": "LE1 1AA", "revision": 2}
        if cv == "available":
            details["cv"] = {"label": "My CV", "path": str(self.cv)}
        elif cv == "missing":
            details["cv"] = {"label": "Missing CV",
                             "path": str(self.root / "missing.txt")}
        if profile == "blank_name":
            details["name"] = "  "
        elif profile == "blank_all":
            details.pop("name")
            details["phone"] = ""
            details["postcode"] = " "
        elif profile == "missing":
            details = {}
        apps = deepcopy(records) if records is not None else (
            [record(previous)] if previous is not None else [])
        return user, vacancy, details, apps

    def check(self, expected, warnings=(), save_ok=True, inputs=None, **changes):
        user, vacancy, profile, apps = (self.inputs(**changes)
                                        if inputs is None else inputs)
        before = deepcopy((user, vacancy, profile, apps))
        initial_file = {"applications": deepcopy(apps), "other": ["keep me"]}
        self.data.write_text(json.dumps(initial_file), encoding="utf-8")
        # A missing parent directory makes saving fail without touching real files.
        target = self.data if save_ok else self.root / "absent" / "data.json"
        with patch("jobfinder.DATA_FILE", str(target)):
            actual = start_application(user, vacancy, profile, apps, TODAY)
        self.assertEqual(actual, expected)
        self.assertEqual((user, vacancy, profile), before[:3])
        if " started with " in expected:
            self.assertEqual(len(apps), len(before[3]) + 1)
            self.assertEqual(apps[:-1], before[3])
            draft = apps[-1]
            self.assertEqual(draft["id"], expected.split()[1])
            self.assertEqual(draft["status"], "draft")
            self.assertEqual(draft["user_id"], user["id"])
            self.assertEqual(draft["email"], user["email"])
            self.assertEqual(draft["vacancy_id"], vacancy["id"])
            self.assertEqual(draft["vacancy_title"], vacancy["title"])
            self.assertEqual(draft["organisation_id"], vacancy.get("organisation_id", ""))
            for field in ("name", "phone", "postcode"):
                self.assertEqual(draft[field], profile.get(field, ""))
            self.assertEqual(draft["cv"], profile.get("cv", {}))
            if "cv" in profile:
                self.assertIsNot(draft["cv"], profile["cv"])
            self.assertEqual(draft["warnings"], list(warnings))
            self.assertEqual(draft["revision"], 1)
            self.assertEqual(draft["profile_revision"], profile["revision"])
            self.assertEqual(draft["vacancy_revision"], vacancy.get("revision", 1))
            self.assertEqual(draft["created"], TODAY)
            self.assertEqual(draft["submitted"], "")
            self.assertEqual(draft["cover_letter"], "")
            self.assertEqual(draft["history"], [])
            self.assertEqual(draft["follow_up"], "")
            self.assertEqual(draft["request_id"], "")
            self.assertEqual(draft["receipt"], "")
            self.assertEqual(draft["assessment"], {})
            self.assertEqual(draft["assessment_revision"], 0)
            initial_file["applications"] = apps
        else:
            self.assertEqual(apps, before[3])
        self.assertEqual(json.loads(self.data.read_text(encoding="utf-8")),
                         initial_file)
        return apps


import random
import string
from datetime import date, timedelta

class TestStartApplicationRandomTesting(DraftFixture):
    def setUp(self):
        super().setUp()
        self.rng = random.Random(21)

    def random_day(self, low, high):
        return (date.fromisoformat(TODAY)
                + timedelta(days=self.rng.randint(low, high))).isoformat()

    def test_RT01_random_valid_dates_and_profiles(self):
        for i in range(40):
            publish = self.random_day(-365, 0)
            deadline = self.rng.choice(["", self.random_day(0, 365)])
            name = "".join(self.rng.choices(string.ascii_letters, k=self.rng.randint(1, 40)))
            data = self.inputs(publish=publish, deadline=deadline)
            data[2]["name"] = name
            with self.subTest(trial=i, publish=publish, deadline=deadline):
                self.check("Draft A1 started with 0 warning(s)", inputs=data)

    def test_RT02_random_future_publications(self):
        for i in range(40):
            publish = self.random_day(1, 365)
            with self.subTest(trial=i, publish=publish):
                self.check("Error: applications do not open until " + publish,
                           publish=publish, deadline=self.random_day(366, 730))

    def test_RT03_random_expired_deadlines(self):
        for i in range(40):
            deadline = self.random_day(-365, -1)
            with self.subTest(trial=i, deadline=deadline):
                self.check(EXPIRED, publish=self.random_day(-730, -366),
                           deadline=deadline)

    def test_RT04_random_application_statuses(self):
        completed = ["withdrawn", "unsuccessful"]
        active = ["submitted", "under review", "shortlisted", "interview", "offered"]
        for i in range(40):
            status = self.rng.choice(["draft"] + completed + active)
            if status == "draft":
                expected = "Draft A1 reopened"
            elif status in completed:
                expected = "Draft A2 started with 0 warning(s)"
            else:
                expected = "Error: you have already applied (application A1)"
            with self.subTest(trial=i, status=status):
                self.check(expected, previous=status)

    def test_RT05_random_missing_fields_and_cv(self):
        for i in range(40):
            fields = ["name", "phone", "postcode"]
            missing = [f for f in fields if self.rng.choice([False, True])]
            cv = self.rng.choice(["available", "missing", "absent"])
            data = self.inputs(cv=cv)
            for field in missing:
                data[2][field] = self.rng.choice(["", " ", "  "])
            warnings = []
            if missing:
                warnings.append("Missing from your profile: " + ", ".join(missing))
            if cv != "available":
                warnings.append(NO_CV)
            with self.subTest(trial=i, missing=missing, cv=cv):
                self.check(f"Draft A1 started with {len(warnings)} warning(s)",
                           warnings, inputs=data)

    def test_RT06_random_persistence_failures(self):
        for i in range(40):
            status = self.rng.choice([None, "withdrawn", "unsuccessful"])
            with self.subTest(trial=i, status=status):
                self.check(SAVE_FAILED, previous=status, save_ok=False,
                           profile=self.rng.choice(["complete", "blank_name"]),
                           cv=self.rng.choice(["available", "absent", "missing"]))


if __name__ == "__main__":
    unittest.main()
