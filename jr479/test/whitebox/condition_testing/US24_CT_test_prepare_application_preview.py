"""US24 - condition testing."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from jobfinder.applications import preview_cv_details
from copy import deepcopy

from jobfinder.applications import prepare_application_preview

TODAY = "2026-12-14"
MISSING = "There is no draft to preview"
LOCKED = "Only draft applications can be previewed"
CONTACT = "Your name, email and phone number are needed"
CV = "This vacancy needs a CV"
UNREADABLE = "Your CV file cannot be opened"
LETTER = "This vacancy needs a cover letter"
OPTIONAL = "No cover letter (it is optional)"
PROFILE = "Your profile has changed since the draft was made"
VACANCY = "The vacancy has changed since the draft was made"
CLOSED = "The vacancy is not taking applications"


class PreviewFixture(unittest.TestCase):
    def inputs(self, status="draft", name="Sam Taylor", email="sam@example.com",
               phone="123", cv="ready", cv_required=True, letter="My letter",
               required=False, profile_rev=2, vacancy_rev=3, advert="published",
               publish="2026-12-13", deadline="2026-12-15"):
        draft = {"id": "A1", "name": name, "email": email, "phone": phone,
                 "status": status, "profile_revision": 2, "vacancy_revision": 3,
                 "vacancy_title": "Analyst", "cover_letter": letter}
        profile = {"revision": profile_rev, "name": "New profile name"}
        vacancy = {"title": "Data Analyst", "revision": vacancy_rev,
                   "cv_required": cv_required, "cover_letter_required": required,
                   "status": advert, "publish_date": publish, "deadline": deadline}
        details = {"label": "Sam CV", "readable": cv == "ready"}
        return ({} if status == "missing" else draft,
                {} if profile_rev is None else profile,
                {} if advert == "removed" else vacancy,
                {} if cv == "absent" else details)

    def check(self, blocking=(), warnings=(), inputs=None, today=TODAY,
              function=prepare_application_preview, **changes):
        args = self.inputs(**changes) if inputs is None else inputs
        before = deepcopy(args)
        draft, _, vacancy, details = before
        preview, issues, notices = function(*args, today)
        self.assertEqual(args, before)
        self.assertEqual(issues, list(blocking))
        self.assertEqual(notices, list(warnings))
        if MISSING in blocking or LOCKED in blocking:
            self.assertEqual(preview, "")
        else:
            title = vacancy.get("title") or draft.get("vacancy_title") or "Unknown vacancy"
            cv = "none attached" if not details else details.get("label") or "attached CV"
            self.assertEqual(preview, "\n".join([
                f"Application for: {title}",
                "Name: " + (draft.get("name") or ""),
                "Email: " + (draft.get("email") or ""),
                "Phone: " + (draft.get("phone") or ""),
                f"CV: {cv}", "Cover letter:", draft.get("cover_letter") or "(none)"
            ]))
        return preview, issues, notices


class TestPrepareApplicationPreviewConditionTesting(PreviewFixture):
    def test_CT01_no_record(self):
        self.check((MISSING,), status="missing")

    def test_CT02_locked(self):
        self.check((LOCKED,), status="withdrawn")

    def test_CT03_all_fields_valid(self):
        self.check()

    def test_CT04_blank_contact(self):
        self.check((CONTACT,), name=" ")

    def test_CT05_vacancy_missing(self):
        self.check((CLOSED,), advert="removed", cv="absent", letter="")

    def test_CT06_required_no_cv(self):
        self.check((CV,), cv="absent")

    def test_CT07_optional_no_cv(self):
        self.check(cv="absent", cv_required=False)

    def test_CT08_optional_readable_cv(self):
        self.check(cv_required=False)

    def test_CT09_attached_unreadable(self):
        self.check((UNREADABLE,), cv="broken")

    def test_CT10_optional_blank(self):
        self.check(warnings=(OPTIONAL,), letter=" ")

    def test_CT11_required_blank(self):
        self.check((LETTER,), required=True, letter=" ")

    def test_CT12_required_present(self):
        self.check(required=True)

    def test_CT13_missing_profile(self):
        self.check(profile_rev=None)

    def test_CT14_new_profile(self):
        self.check(warnings=(PROFILE,), profile_rev=3)

    def test_CT15_changed_advert(self):
        self.check(warnings=(VACANCY,), vacancy_rev=4)

    def test_CT16_closed(self):
        self.check((CLOSED,), advert="closed")

    def test_CT17_not_yet_published(self):
        self.check((CLOSED,), publish="2026-12-15")

    def test_CT18_no_deadline(self):
        self.check(deadline="")

    def test_CT19_past_deadline(self):
        self.check((CLOSED,), deadline="2026-12-13")

    def check_attachment(self, cv, issues):
        draft, profile, vacancy, _ = self.inputs()
        details = preview_cv_details(cv)
        self.check(issues, inputs=(draft, profile, vacancy, details))

    def test_CT20_no_attachment(self):
        self.check_attachment({}, (CV,))

    def test_CT21_empty_file(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "cv.txt"
            path.touch()
            self.check_attachment({"path": str(path)}, (UNREADABLE,))

    def test_CT22_missing_file(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "missing.txt"
            self.check_attachment({"path": str(path)}, (UNREADABLE,))

    def test_CT23_non_empty_binary_file(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "cv.bin"
            path.write_bytes(b"\xff\x00")
            self.check_attachment({"path": str(path), "label": "My CV"}, ())

    def test_CT24_file_removed_after_lookup(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "cv.txt"
            path.write_text("CV", encoding="utf-8")
            with patch("builtins.open", side_effect=FileNotFoundError):
                self.check_attachment({"path": str(path)}, (UNREADABLE,))


if __name__ == "__main__":
    unittest.main()
