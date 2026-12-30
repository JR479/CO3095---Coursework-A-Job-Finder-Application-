"""US24 - equivalence partitioning."""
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


class TestPrepareApplicationPreviewEquivalencePartitioning(PreviewFixture):
    def test_EP01_complete_draft(self):
        self.check()

    def test_EP02_no_draft(self):
        self.check((MISSING,), status="missing")

    def test_EP03_submitted(self):
        self.check((LOCKED,), status="submitted")

    def test_EP04_missing_name(self):
        self.check((CONTACT,), name="")

    def test_EP05_missing_email(self):
        self.check((CONTACT,), email="")

    def test_EP06_blank_phone(self):
        self.check((CONTACT,), phone="  ")

    def test_EP07_missing_cv(self):
        self.check((CV,), cv="absent")

    def test_EP08_unreadable_cv(self):
        self.check((UNREADABLE,), cv="unreadable")

    def test_EP09_optional_cv(self):
        self.check(cv_required=False, cv="absent")

    def test_EP10_required_letter(self):
        self.check((LETTER,), required=True, letter="")

    def test_EP11_optional_letter(self):
        self.check(warnings=(OPTIONAL,), letter="")

    def test_EP12_newer_profile(self):
        self.check(warnings=(PROFILE,), profile_rev=5)

    def test_EP13_changed_vacancy(self):
        self.check(warnings=(VACANCY,), vacancy_rev=4)

    def test_EP14_withdrawn_vacancy(self):
        self.check((CLOSED,), advert="removed")

    def test_EP15_future_vacancy(self):
        self.check((CLOSED,), publish="2026-12-20")

    def test_EP16_expired_vacancy(self):
        self.check((CLOSED,), deadline="2026-12-01")


if __name__ == "__main__":
    unittest.main()
