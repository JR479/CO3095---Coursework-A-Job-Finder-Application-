"""US23 - symbolic execution using a bounded model."""
import json
from collections import namedtuple
from functools import lru_cache
from itertools import product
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


Case = namedtuple("Case", "state profile cv advert changed save_ok")
SEED = Case("draft", "update", "keep", "open", False, True)
SEEDS = (SEED, SEED._replace(profile="keep"), SEED._replace(profile=None), SEED._replace(cv=None),
         SEED._replace(profile=None, cv=None))
DECISIONS = 12


def domain():
    for state in ("missing", "submitted", "stale", "no_profile"):
        yield SEED._replace(state=state)
    actions = (None, "keep", "update", "invalid")
    for values in product(actions, actions, ("open", "closed", "expired", "removed"),
                          (False, True), (True, False)):
        yield Case("draft", *values)


def symbolic_trace(case):
    path = []

    def take(number, condition):
        path.append((number, bool(condition)))
        return condition

    for number, state in enumerate(("missing", "submitted", "stale", "no_profile"), 1):
        if take(number, case.state == state):
            return tuple(path)
    for item in ("profile", "cv"):
        action = getattr(case, item)
        if action is None:
            continue
        if take(5, action == "invalid"):
            return tuple(path)
        if not take(6, action == "keep"):
            take(7, item == "profile")
    if not take(8, case.advert == "removed"):
        take(9, case.changed)
    if not take(10, case.advert == "expired"):
        take(11, case.advert == "closed")
    take(12, not case.save_ok)
    return tuple(path)


def check_symbolic_case(fixture, case, function=refresh_application_draft):
    errors = {"missing": MISSING, "submitted": LOCKED,
              "stale": CONFLICT, "no_profile": NO_PROFILE}
    error = errors.get(case.state)
    choices = {}
    notes = []
    updates = []
    for item in ("profile", "cv"):
        action = getattr(case, item)
        if action is None:
            continue
        choices[item] = action
        if action == "invalid":
            error = error or invalid(item)
        if action == "update":
            updates.append(item)
        notes.append(item + ": " + action)
    if case.changed and case.advert != "removed":
        notes.append(CHANGED)
    if case.advert != "open":
        notes.append({"expired": EXPIRED, "closed": CLOSED, "removed": REMOVED}[case.advert])
    if not case.save_ok:
        error = error or SAVE_FAILED
    revision = 3 if case.profile else 2
    return fixture.check(
        notes, error=error, choices=choices, updates=updates, save_ok=case.save_ok,
        started=3 if case.state == "stale" else 4,
        status=case.state if case.state in ("missing", "submitted") else "draft",
        profile_rev=None if case.state == "no_profile" else revision,
        cv_version=2 if case.cv else 1, vacancy_rev=4 if case.changed else 3,
        advert=case.advert if case.advert in ("closed", "removed") else "published",
        deadline="2026-12-13" if case.advert == "expired" else "2026-12-15",
        can_submit=case.advert == "open", function=function)


@lru_cache(maxsize=1)
def witnesses():
    # Keep one example for each feasible prefix in the bounded model.
    examples = {}
    for case in domain():
        path = symbolic_trace(case)
        for end in range(len(path) + 1):
            examples.setdefault(path[:end], case)
    return examples


def solve_path(prefix):
    return witnesses().get(prefix)


class TestRefreshApplicationDraftSymbolicExecution(DraftFixture):
    def test_SE01_early_returns(self):
        for decision in range(1, 5):
            prefix = tuple((i, False) for i in range(1, decision)) + ((decision, True),)
            with self.subTest(path=prefix):
                case = solve_path(prefix)
                self.assertIsNotNone(case)
                self.assertEqual(symbolic_trace(case), prefix)
                check_symbolic_case(self, case)

    def test_SE02_feasible_paths(self):
        paths = {symbolic_trace(case) for case in domain()}
        for path in sorted(paths):
            with self.subTest(path=path):
                case = solve_path(path)
                self.assertIsNotNone(case)
                self.assertEqual(symbolic_trace(case), path)
                check_symbolic_case(self, case)
        outcomes = {step for path in paths for step in path}
        self.assertEqual(outcomes, set(product(range(1, DECISIONS + 1), (False, True))))

    def test_SE03_infeasible_prefix(self):
        self.assertIsNone(solve_path(((1, True), (2, False))))


if __name__ == "__main__":
    unittest.main()
