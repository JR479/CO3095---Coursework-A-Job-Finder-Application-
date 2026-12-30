"""US24 - loop testing."""
from unittest.mock import patch
import unittest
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


class TestPrepareApplicationPreviewLoopTesting(PreviewFixture):
    def check_reads(self, expected, **changes):
        # any() stops as soon as it hits a blank contact field.
        reads = []

        class Contacts(dict):
            def get(self, key, default=None):
                if key in ("name", "email", "phone"):
                    reads.append(key)
                return super().get(key, default)

        draft, profile, vacancy, cv = self.inputs(**changes)
        draft = Contacts(draft)
        with patch("jobfinder.applications._preview_text", return_value="Preview"):
            _, issues, _ = prepare_application_preview(draft, profile, vacancy, cv, TODAY)
        self.assertEqual(reads, expected)
        return issues

    def test_LT01_zero_checks_for_submitted(self):
        self.assertEqual(self.check_reads([], status="submitted"), [LOCKED])

    def test_LT02_stop_at_name(self):
        self.assertEqual(self.check_reads(["name"], name=""), [CONTACT])

    def test_LT03_stop_at_email(self):
        self.assertEqual(self.check_reads(["name", "email"], email=""), [CONTACT])

    def test_LT04_stop_at_phone(self):
        self.assertEqual(self.check_reads(["name", "email", "phone"], phone=""), [CONTACT])

    def test_LT05_all_contact_fields_present(self):
        self.assertEqual(self.check_reads(["name", "email", "phone"]), [])

    def test_LT06_report_missing_contact_details_once(self):
        self.check((CONTACT,), name="", email="", phone="")


if __name__ == "__main__":
    unittest.main()
