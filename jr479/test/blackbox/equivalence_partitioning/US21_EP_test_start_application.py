"""US21 - equivalence partitioning.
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


class TestStartApplicationEquivalencePartitioning(DraftFixture):
    def test_EP01_valid_draft(self):
        self.check("Draft A1 started with 0 warning(s)")

    def test_EP02_missing_vacancy(self):
        self.check(MISSING_VACANCY, status="missing")

    def test_EP03_closed_vacancy(self):
        self.check(UNPUBLISHED, status="closed")

    def test_EP04_unpublished_vacancy(self):
        self.check(UNPUBLISHED, status="draft")

    def test_EP05_future_publication(self):
        self.check(FUTURE, publish="2026-12-15")

    def test_EP06_expired_deadline(self):
        self.check(EXPIRED, deadline="2026-12-13")

    def test_EP07_no_deadline(self):
        self.check("Draft A1 started with 0 warning(s)", deadline="")

    def test_EP08_existing_draft(self):
        self.check("Draft A1 reopened", previous="draft")

    def test_EP09_already_submitted(self):
        self.check("Error: you have already applied (application A1)",
                   previous="submitted")

    def test_EP10_withdrawn_application(self):
        # A withdrawn application should not block a new draft.
        self.check("Draft A2 started with 0 warning(s)", previous="withdrawn")

    def test_EP11_unsuccessful_application(self):
        self.check("Draft A2 started with 0 warning(s)", previous="unsuccessful")

    def test_EP12_missing_profile(self):
        self.check(NO_PROFILE, profile="missing")

    def test_EP13_incomplete_profile(self):
        self.check("Draft A1 started with 1 warning(s)", (MISSING_NAME,),
                   profile="blank_name")

    def test_EP14_missing_cv_record(self):
        self.check("Draft A1 started with 1 warning(s)", (NO_CV,), cv="absent")

    def test_EP15_cv_file_removed(self):
        self.check("Draft A1 started with 1 warning(s)", (NO_CV,), cv="missing")

    def test_EP16_save_failure(self):
        self.check(SAVE_FAILED, save_ok=False)

    def test_EP17_other_users_application(self):
        self.check("Draft A2 started with 0 warning(s)",
                   records=[record("submitted", user_id="U2")])

    def test_EP18_application_for_another_vacancy(self):
        self.check("Draft A2 started with 0 warning(s)",
                   records=[record("submitted", vacancy_id="V2")])


if __name__ == "__main__":
    unittest.main()
