"""US23 - condition testing."""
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


class TestRefreshApplicationDraftConditionTesting(DraftFixture):
    def test_CT01_empty_draft(self):
        self.check(error=MISSING, status="missing")

    def test_CT02_not_editable(self):
        self.check(error=LOCKED, status="withdrawn")

    def test_CT03_stale(self):
        self.check(error=CONFLICT, started=5)

    def test_CT04_profile_not_found(self):
        self.check(error=NO_PROFILE, profile_rev=None)

    def test_CT05_unchanged_ignores_choices(self):
        self.check(choices={"cv": "bad"})

    def test_CT06_invalid_change(self):
        self.check(error=invalid("profile"), profile_rev=4)

    def test_CT07_keep_choice(self):
        self.check(("cv: keep",), cv_version=3, choices={"cv": "keep"})

    def test_CT08_profile_update(self):
        self.check(("profile: update",), profile_rev=3, choices={"profile": "update"}, updates=("profile",))

    def test_CT09_cv_update(self):
        self.check(("cv: update",), cv_version=3, choices={"cv": "update"}, updates=("cv",))

    def test_CT10_no_vacancy(self):
        self.check((REMOVED,), advert="removed", can_submit=False)

    def test_CT11_changed_vacancy(self):
        self.check((CHANGED,), vacancy_rev=6)

    def test_CT12_no_deadline(self):
        self.check(deadline="")

    def test_CT13_expired(self):
        self.check((EXPIRED,), deadline="2026-12-13", can_submit=False)

    def test_CT14_future(self):
        self.check((CLOSED,), publish="2026-12-15", can_submit=False)

    def test_CT15_unpublished(self):
        self.check((CLOSED,), advert="draft", deadline="", can_submit=False)

    def test_CT16_open(self):
        self.check(deadline=TODAY)

    def test_CT17_save_rejected(self):
        self.check(error=SAVE_FAILED, save_ok=False)


if __name__ == "__main__":
    unittest.main()
