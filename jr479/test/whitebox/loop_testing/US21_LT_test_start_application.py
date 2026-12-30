"""US21 - loop testing.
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


from jobfinder.applications import _find_application, _missing_profile_fields
from jobfinder import next_id

class CountingList(list):
    def __init__(self, items):
        super().__init__(items)
        self.visits = 0

    def __iter__(self):
        for item in super().__iter__():
            self.visits += 1
            yield item


class CountingProfile(dict):
    def __init__(self, **fields):
        super().__init__(fields)
        self.visits = []

    def get(self, key, default=None):
        self.visits.append(key)
        return super().get(key, default)


class TestStartApplicationLoops(DraftFixture):
    def check_search(self, items, expected):
        tracked = CountingList(items)
        result = _find_application(tracked, "U1", "V1")
        self.assertEqual(result, expected)
        # The entire list is searched because the last match is needed.
        self.assertEqual(tracked.visits, len(items))

    def test_LT01_zero_applications(self):
        self.check_search([], None)

    def test_LT02_one_no_match(self):
        self.check_search([record("draft", user_id="U2")], None)

    def test_LT03_one_match(self):
        match = record("draft")
        self.check_search([match], match)

    def test_LT04_two_first_match(self):
        match = record("draft")
        self.check_search([match, record("draft", "A2", vacancy_id="V2")], match)

    def test_LT05_two_last_match(self):
        first = record("draft")
        last = record("withdrawn", "A2")
        self.check_search([first, last], last)

    def test_LT06_many_last_match(self):
        items = [record("draft", "A" + str(i), user_id="U2")
                 for i in range(1, 101)]
        match = record("submitted", "A101")
        self.check_search(items + [match], match)

    def test_LT07_many_no_match(self):
        self.check_search([record("draft", "A" + str(i), vacancy_id="V2")
                           for i in range(100)], None)

    def test_LT08_many_first_match(self):
        match = record("draft")
        self.check_search([match] + [record("withdrawn", "A" + str(i), user_id="U2")
                                    for i in range(2, 101)], match)

    def check_fields(self, profile, expected):
        self.assertEqual(_missing_profile_fields(profile), expected)
        self.assertEqual(profile.visits, ["name", "phone", "postcode"])

    # This loop always runs three times; vary the number of missing fields.
    def test_LT09_all_fields_present(self):
        self.check_fields(CountingProfile(name="Sam", phone="123", postcode="LE1"), [])

    def test_LT10_one_field_missing(self):
        self.check_fields(CountingProfile(name=" ", phone="123", postcode="LE1"), ["name"])

    def test_LT11_two_fields_missing(self):
        self.check_fields(CountingProfile(name="Sam", phone=""), ["phone", "postcode"])

    def test_LT12_three_fields_missing(self):
        self.check_fields(CountingProfile(), ["name", "phone", "postcode"])

    # next_id starts at len(records) + 1; collisions force extra while passes.
    def test_LT13_next_id_no_collision(self):
        self.assertEqual(next_id([], "A"), "A1")

    def test_LT14_next_id_one_collision(self):
        self.assertEqual(next_id([record("withdrawn", "A2")], "A"), "A3")

    def test_LT15_next_id_two_collisions(self):
        self.assertEqual(next_id([record("withdrawn", "A3"), record("withdrawn", "A4")],
                                 "A"), "A5")

    def test_LT16_collision_through_start_application(self):
        self.check("Draft A5 started with 0 warning(s)", records=[
            record("withdrawn", "A3"), record("withdrawn", "A4")])

    def test_LT17_latest_match_through_start_application(self):
        self.check("Draft A3 started with 0 warning(s)", records=[
            record("submitted"), record("withdrawn", "A2")])

    def test_LT18_missing_fields_through_start_application(self):
        self.check("Draft A1 started with 1 warning(s)", (MISSING_ALL,),
                   profile="blank_all")


if __name__ == "__main__":
    unittest.main()
