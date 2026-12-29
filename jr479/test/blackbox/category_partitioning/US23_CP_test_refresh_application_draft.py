"""US23 - category partitioning."""
import json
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


class TestRefreshApplicationDraftCategoryPartitioning(DraftFixture):
    def test_CP01_keep_profile_keep_cv(self):
        self.check(("profile: keep", "cv: keep"), profile_rev=3, cv_version=2,
                   choices={"profile": "keep", "cv": "keep"}, updates=())

    def test_CP02_keep_profile_update_cv(self):
        self.check(("profile: keep", "cv: update"), profile_rev=3, cv_version=2,
                   choices={"profile": "keep", "cv": "update"}, updates=('cv',))

    def test_CP03_update_profile_keep_cv(self):
        self.check(("profile: update", "cv: keep"), profile_rev=3, cv_version=2,
                   choices={"profile": "update", "cv": "keep"}, updates=('profile',))

    def test_CP04_update_profile_update_cv(self):
        self.check(("profile: update", "cv: update"), profile_rev=3, cv_version=2,
                   choices={"profile": "update", "cv": "update"}, updates=('profile', 'cv'))

    def test_CP05_submitted_and_stale(self):
        self.check(error=LOCKED, status="submitted", started=1)

    def test_CP06_stale_missing_profile(self):
        self.check(error=CONFLICT, started=1, profile_rev=None)

    def test_CP07_bad_second_choice(self):
        self.check(error=invalid("cv"), profile_rev=3, cv_version=2,
                   choices={"profile": "update", "cv": "replace"})

    def test_CP08_new_title_after_deadline(self):
        self.check((CHANGED, EXPIRED), vacancy_rev=4,
                   deadline="2026-12-13", can_submit=False)

    def test_CP09_keep_cv_after_removal(self):
        self.check(("cv: keep", REMOVED), advert="removed", cv_version=3,
                   choices={"cv": "keep"}, can_submit=False)

    def test_CP10_failed_combined_update(self):
        self.check(error=SAVE_FAILED, profile_rev=3, cv_version=2,
                   choices={"profile": "update", "cv": "update"}, save_ok=False)

    def test_CP11_profile_without_phone(self):
        args = self.inputs(profile_rev=3)
        del args[1]["phone"]
        self.check(("profile: update",), inputs=args,
                   choices={"profile": "update"}, updates=("profile",))

    def test_CP12_cv_removed_by_user(self):
        args = self.inputs()
        del args[1]["cv"]
        self.check(("cv: update",), inputs=args, choices={"cv": "update"},
                   updates=("cv",))


if __name__ == "__main__":
    unittest.main()
