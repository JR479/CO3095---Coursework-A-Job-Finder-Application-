"""US24 - random testing."""
import random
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


class TestPrepareApplicationPreviewRandomTesting(PreviewFixture):
    def setUp(self):
        super().setUp()
        self.rng = random.Random(24479)

    def test_RT01_random_contact_details(self):
        for trial in range(60):
            values = {k: self.rng.choice(["", "  ", "value", "a"]) for k in
                      ("name", "email", "phone")}
            with self.subTest(trial=trial, fields=values):
                valid = all(value.strip() for value in values.values())
                self.check(() if valid else (CONTACT,), **values)

    def test_RT02_random_attachments(self):
        for trial in range(60):
            cv = self.rng.choice(["ready", "absent", "broken"])
            needed = self.rng.choice([True, False])
            letter = self.rng.choice(["", "Hello"])
            required = self.rng.choice([True, False])
            issues = []
            if cv == "absent" and needed:
                issues.append(CV)
            if cv == "broken":
                issues.append(UNREADABLE)
            if not letter and required:
                issues.append(LETTER)
            warnings = (OPTIONAL,) if not required and not letter else ()
            with self.subTest(trial=trial):
                self.check(issues, warnings, cv=cv, cv_required=needed,
                           letter=letter, required=required)

    def test_RT03_random_revisions(self):
        for trial in range(50):
            profile = self.rng.randint(1, 6)
            vacancy = self.rng.randint(1, 6)
            warnings = []
            if profile > 2:
                warnings.append(PROFILE)
            if vacancy != 3:
                warnings.append(VACANCY)
            with self.subTest(trial=trial):
                self.check(warnings=warnings, profile_rev=profile, vacancy_rev=vacancy)

    def test_RT04_random_dates(self):
        for trial in range(40):
            day = self.rng.randint(1, 31)
            with self.subTest(trial=trial, day=day):
                self.check(() if 13 <= day <= 15 else (CLOSED,), today=f"2026-12-{day:02}")


if __name__ == "__main__":
    unittest.main()
