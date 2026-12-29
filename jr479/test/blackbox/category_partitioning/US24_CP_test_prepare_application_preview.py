"""US24 - category partitioning."""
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


class TestPrepareApplicationPreviewCategoryPartitioning(PreviewFixture):
    def test_CP01_missing_both_attachments(self):
        self.check((CV, LETTER), cv="absent", required=True, letter="")

    def test_CP02_optional_both(self):
        self.check(warnings=(OPTIONAL,), cv_required=False, cv="absent", letter="")

    def test_CP03_required_cv_optional_letter(self):
        self.check((CV,), (OPTIONAL,), cv="absent", letter="")

    def test_CP04_optional_cv_required_letter(self):
        self.check((LETTER,), cv_required=False, cv="absent", required=True, letter="")

    def test_CP05_optional_broken_cv(self):
        self.check((UNREADABLE,), cv_required=False, cv="broken")

    def test_CP06_stale_both(self):
        self.check(warnings=(PROFILE, VACANCY), profile_rev=3, vacancy_rev=5)

    def test_CP07_all_warnings(self):
        self.check(warnings=(OPTIONAL, PROFILE, VACANCY), profile_rev=3, vacancy_rev=5, letter="")

    def test_CP08_closed_missing_fields(self):
        self.check((CONTACT, CV, LETTER, CLOSED), phone="", cv="absent", letter="", required=True, advert="closed")

    def test_CP09_closed_and_stale(self):
        self.check((CLOSED,), (PROFILE, VACANCY), profile_rev=3, vacancy_rev=4, advert="closed")

    def test_CP10_removed_and_blank(self):
        self.check((CLOSED,), advert="removed", letter="", cv="absent")

    def test_CP11_required_cv_and_warnings(self):
        self.check((CV,), (OPTIONAL, PROFILE), cv="absent", letter="", profile_rev=3)

    def test_CP12_locked_and_incomplete(self):
        self.check((LOCKED,), status="submitted", phone="", cv="absent")


if __name__ == "__main__":
    unittest.main()
