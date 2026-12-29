"""US24 - boundary value analysis."""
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


class TestPrepareApplicationPreviewBoundaryValueAnalysis(PreviewFixture):
    def test_BVA01_before_opening(self):
        self.check((CLOSED,), publish="2026-12-15")

    def test_BVA02_on_opening(self):
        self.check(publish=TODAY)

    def test_BVA03_after_opening(self):
        self.check(publish="2026-12-13")

    def test_BVA04_before_deadline(self):
        self.check(deadline="2026-12-15")

    def test_BVA05_on_deadline(self):
        self.check(deadline=TODAY)

    def test_BVA06_after_deadline(self):
        self.check((CLOSED,), deadline="2026-12-13")

    def test_BVA07_open_for_one_day(self):
        self.check(publish=TODAY, deadline=TODAY)

    def test_BVA08_no_deadline(self):
        self.check(deadline="")

    def test_BVA09_previous_profile_revision(self):
        self.check(profile_rev=1)

    def test_BVA10_same_profile_revision(self):
        self.check(profile_rev=2)

    def test_BVA11_next_profile_revision(self):
        self.check(warnings=(PROFILE,), profile_rev=3)

    def test_BVA12_same_vacancy_revision(self):
        self.check(vacancy_rev=3)

    def test_BVA13_new_vacancy_revision(self):
        self.check(warnings=(VACANCY,), vacancy_rev=4)

    def test_BVA14_empty_letter(self):
        self.check((LETTER,), letter="", required=True)

    def test_BVA15_one_letter_character(self):
        self.check(letter="X", required=True)

    def test_BVA16_one_name_character(self):
        self.check(name="A")


if __name__ == "__main__":
    unittest.main()
