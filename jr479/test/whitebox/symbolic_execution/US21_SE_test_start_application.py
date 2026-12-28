"""US21 - symbolic execution using a bounded model.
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


from collections import namedtuple
from functools import lru_cache
from itertools import product

# A small finite domain is enough to represent each decision in US21.
Case = namedtuple("Case", "status publish deadline previous profile cv save_ok")
SEED = Case("published", "2026-12-13", "2026-12-15", None,
            "complete", "available", True)


def symbolic_trace(case):
    """Model the ten if-statements in start_application in source order."""
    path = []
    def take(number, condition):
        path.append((number, bool(condition)))
        return condition

    if take(1, case.status == "missing"):
        return tuple(path)
    if take(2, case.status != "published"):
        return tuple(path)
    if take(3, case.publish > TODAY):
        return tuple(path)
    if take(4, bool(case.deadline) and case.deadline < TODAY):
        return tuple(path)
    if take(5, case.previous == "draft"):
        return tuple(path)
    if take(6, case.previous not in (None, "withdrawn", "unsuccessful")):
        return tuple(path)
    if take(7, case.profile == "missing"):
        return tuple(path)
    take(8, case.profile in ("blank_name", "blank_all"))
    take(9, case.cv != "available")
    take(10, not case.save_ok)
    return tuple(path)


@lru_cache(maxsize=1)
def domain():
    return tuple(Case(*values) for values in product(
        ("published", "missing", "closed"),
        ("2026-12-13", "2026-12-15", TODAY),
        ("2026-12-15", "2026-12-13", "", TODAY, None),
        (None, "draft", "submitted", "withdrawn", "unsuccessful"),
        ("complete", "missing", "blank_name", "blank_all"),
        ("available", "absent", "missing"),
        (True, False)))


@lru_cache(maxsize=None)
def solve_path(prefix):
    # Search for a concrete assignment that satisfies every requested outcome.
    for case in domain():
        if symbolic_trace(case)[:len(prefix)] == prefix:
            return case
    return None


def expected_result(case):
    # Use the terminal path and the expected draft state as the oracle.
    trace = symbolic_trace(case)
    number, outcome = trace[-1]
    early = {1: MISSING_VACANCY, 2: UNPUBLISHED,
             3: "Error: applications do not open until " + case.publish,
             4: EXPIRED, 5: "Draft A1 reopened",
             6: "Error: you have already applied (application A1)",
             7: NO_PROFILE}
    if number in early:
        return early[number], ()
    if outcome:
        return SAVE_FAILED, ()
    warnings = []
    if case.profile == "blank_name":
        warnings.append(MISSING_NAME)
    elif case.profile == "blank_all":
        warnings.append(MISSING_ALL)
    if case.cv != "available":
        warnings.append(NO_CV)
    # Previous history, if permitted, has one record in this model.
    identifier = "A1" if case.previous is None else "A2"
    return f"Draft {identifier} started with {len(warnings)} warning(s)", tuple(warnings)


def case_inputs(fixture, case):
    return fixture.inputs(status=case.status, publish=case.publish,
                          deadline=case.deadline, previous=case.previous,
                          profile=case.profile, cv=case.cv)


def check_symbolic_case(fixture, case):
    expected, warnings = expected_result(case)
    fixture.check(expected, warnings, save_ok=case.save_ok,
                  inputs=case_inputs(fixture, case))


class TestStartApplicationSymbolicExecution(DraftFixture):
    def test_SE01_early_exit_paths(self):
        for decision in range(1, 8):
            prefix = tuple((i, False) for i in range(1, decision)) + ((decision, True),)
            with self.subTest(path=prefix):
                case = solve_path(prefix)
                self.assertIsNotNone(case)
                self.assertEqual(symbolic_trace(case), prefix)
                check_symbolic_case(self, case)

    def test_SE02_save_and_warning_combinations(self):
        # All eight outcomes of missing fields, missing CV and save failure.
        prefix = tuple((i, False) for i in range(1, 8))
        for missing, cv, failed in product((False, True), repeat=3):
            path = prefix + ((8, missing), (9, cv), (10, failed))
            with self.subTest(path=path):
                case = solve_path(path)
                self.assertIsNotNone(case)
                self.assertEqual(symbolic_trace(case), path)
                check_symbolic_case(self, case)

    def test_SE03_domain_has_fifteen_paths(self):
        self.assertEqual(len({symbolic_trace(case) for case in domain()}), 15)

    def test_SE04_contradictory_prefix(self):
        # A missing vacancy exits immediately, so D2 cannot follow it.
        self.assertIsNone(solve_path(((1, True), (2, False))))

    def test_SE05_reapplication_paths(self):
        for previous in ("withdrawn", "unsuccessful"):
            with self.subTest(previous=previous):
                case = SEED._replace(previous=previous)
                self.assertEqual(symbolic_trace(case), symbolic_trace(SEED))
                check_symbolic_case(self, case)

    def test_SE06_date_and_cv_variants(self):
        for case in (SEED._replace(publish=TODAY, deadline=TODAY),
                     SEED._replace(deadline=None),
                     SEED._replace(deadline=""),
                     SEED._replace(profile="blank_all", cv="missing"),
                     SEED._replace(cv="absent")):
            with self.subTest(case=case):
                check_symbolic_case(self, case)


if __name__ == "__main__":
    unittest.main()
