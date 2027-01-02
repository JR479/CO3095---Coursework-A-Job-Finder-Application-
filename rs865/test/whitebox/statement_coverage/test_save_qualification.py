"""WHITE-BOX TEST: STATEMENT COVERAGE for US07 save_qualification.
Technique: statement coverage. Every statement must run at least once.
Each `return` line sits behind its own `if`, so each needs its own test.
Tool: python -m coverage run"""
import unittest

from jobfinder import accounts

TODAY = "2026-12-14"
NO_ITEM = "Error: there is no qualification with that id on your profile"
NO_TITLE = "Error: the qualification needs a title"
BAD_START = "Error: the start date must be a real date (YYYY-MM-DD)"
NO_AWARD = "Error: a completed qualification needs an award date"
AWARD_FIRST = "Error: the award date is before the start date"
FUTURE_AWARD = "Error: the award date is in the future"
STILL_ONGOING = ("Error: a course that is still ongoing cannot have a "
                 "result, an award date or an expiry date yet")
NO_EXPIRY = "Error: a degree does not expire, so leave the expiry date blank"
BAD_EXPIRY = "Error: the expiry date must be a real date (YYYY-MM-DD)"
EXPIRY_FIRST = "Error: the expiry date is before the award date"
DUPLICATE = "Error: this qualification is already on your profile"
SAVED = "Qualification saved: Food Hygiene"


def make_profile():
    """One completed qualification (U1-Q1) and one ongoing (U1-Q2)."""
    return {"id": "U1", "revision": 4, "qualifications": [
        {"id": "U1-Q1", "title": "First Aid", "type": "certificate",
         "start_date": "2023-02-27", "status": "completed",
         "award_date": "2023-03-01", "result": "Pass",
         "expiry_date": "2026-03-01"},
        {"id": "U1-Q2", "title": "Data Science", "type": "degree",
         "start_date": "2026-09-28", "status": "ongoing",
         "award_date": "", "result": "", "expiry_date": ""}]}


def make_item(**changes):
    """A valid new completed certificate, with any changes given."""
    item = {"id": "", "title": "Food Hygiene", "type": "certificate",
            "start_date": "2025-01-06", "status": "completed",
            "award_date": "2025-06-30", "result": "Pass",
            "expiry_date": ""}
    item.update(changes)
    return item


def save(profile, **changes):
    return accounts.save_qualification(profile, make_item(**changes), TODAY)

COPY = {"title": "First Aid", "start_date": "2023-02-27",
        "award_date": "2023-03-01"}       # the same award as U1-Q1


class TestQualificationStatementCoverage(unittest.TestCase):

    def check_refused(self, message, **changes):
        """The message is right, and the profile was not changed."""
        profile = make_profile()
        self.assertEqual(save(profile, **changes), message)
        self.assertEqual(profile, make_profile())

    def check_added(self, **changes):
        """The qualification is added at the end, the others are kept."""
        profile, item = make_profile(), make_item(**changes)
        self.assertEqual(save(profile, **changes),
                         "Qualification saved: " + item["title"])
        item["id"] = "U1-Q3"
        self.assertEqual(profile["qualifications"],
                         make_profile()["qualifications"] + [item])
        self.assertEqual(profile["revision"], 5)

    def check_edited(self, **changes):
        """U1-Q1 is replaced where it stands, and nothing is added."""
        profile = make_profile()
        self.assertEqual(save(profile, id="U1-Q1", **changes), SAVED)
        self.assertEqual(profile["qualifications"], [
            make_item(id="U1-Q1", **changes),
            make_profile()["qualifications"][1]])
        self.assertEqual(profile["revision"], 5)

    # Store it, raise the revision, last return. In _store_item: make an
    # id and add it.
    def test_stmt_new(self):
        self.check_added()

    # In _store_item: update the one that is already there.
    def test_stmt_edit(self):
        self.check_edited()

    # Return of the id check.
    def test_stmt_no_such_id(self):
        self.check_refused(NO_ITEM, id="U1-Q9")

    # Return in decision 1.
    def test_stmt_no_title(self):
        self.check_refused(NO_TITLE, title="")

    # Return in decision 2.
    def test_stmt_bad_start(self):
        self.check_refused(BAD_START, start_date="")

    # Return in decision 3.
    def test_stmt_no_award(self):
        self.check_refused(NO_AWARD, award_date="")

    # Return in decision 4.
    def test_stmt_award_before_start(self):
        self.check_refused(AWARD_FIRST, award_date="2024-06-30")

    # Return in decision 5.
    def test_stmt_future_award(self):
        self.check_refused(FUTURE_AWARD, award_date="2027-06-30")

    # Return in decision 6.
    def test_stmt_ongoing_with_an_award(self):
        self.check_refused(STILL_ONGOING, status="ongoing")

    # Return in decision 7.
    def test_stmt_type_cannot_expire(self):
        self.check_refused(NO_EXPIRY, type="degree",
                           expiry_date="2028-06-30")

    # First return in decision 8.
    def test_stmt_bad_expiry(self):
        self.check_refused(BAD_EXPIRY, expiry_date="soon")

    # Second return in decision 8.
    def test_stmt_expiry_before_award(self):
        self.check_refused(EXPIRY_FIRST, expiry_date="2025-03-01")

    # Return in decision 9, and return True in _is_duplicate_award.
    def test_stmt_duplicate(self):
        self.check_refused(DUPLICATE, **COPY)


if __name__ == "__main__":
    unittest.main()
