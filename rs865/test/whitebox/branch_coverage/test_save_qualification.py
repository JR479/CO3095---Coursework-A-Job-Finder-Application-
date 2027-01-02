"""WHITE-BOX TEST: BRANCH COVERAGE for US07 save_qualification.
Technique: branch coverage. Every branch must be run at least once.
Each decision has two branches: True and False (the function carries
on). Decision numbers match the comments in jobfinder/accounts.py. Two
checks have no number of their own there: the id check is called 0, and
the second check under number 8 is called 8b.
11 decisions give 22 branches, and 12 tests cover them:
    test_branch_all_decisions_false   False of 0 to 9
    test_branch_0_true ... 9_true     True of 0 to 9 and 8b
Two more tests cover the branches of the helpers _store_item and
_is_duplicate_award.
Tool: python -m coverage run --branch"""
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

ONGOING = {"status": "ongoing", "award_date": "", "result": ""}
COPY = {"title": "First Aid", "start_date": "2023-02-27",
        "award_date": "2023-03-01"}       # the same award as U1-Q1


class TestQualificationBranchCoverage(unittest.TestCase):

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

    def test_branch_all_decisions_false(self):
        self.check_added(expiry_date="2028-06-30")

    def test_branch_0_true(self):
        self.check_refused(NO_ITEM, id="U1-Q9")

    def test_branch_1_true(self):
        self.check_refused(NO_TITLE, title="")

    def test_branch_2_true(self):
        self.check_refused(BAD_START, start_date="2025-02-30")

    def test_branch_3_true(self):
        self.check_refused(NO_AWARD, award_date="")

    def test_branch_4_true(self):
        self.check_refused(AWARD_FIRST, award_date="2024-06-30")

    def test_branch_5_true(self):
        self.check_refused(FUTURE_AWARD, award_date="2027-06-30")

    def test_branch_6_true(self):
        self.check_refused(STILL_ONGOING, **dict(ONGOING, result="Pass"))

    def test_branch_7_true(self):
        self.check_refused(NO_EXPIRY, type="degree",
                           expiry_date="2028-06-30")

    def test_branch_8_true(self):
        self.check_refused(BAD_EXPIRY, expiry_date="2028-06-31")

    def test_branch_8b_true(self):
        self.check_refused(EXPIRY_FIRST, expiry_date="2025-03-01")

    def test_branch_9_true(self):
        self.check_refused(DUPLICATE, **COPY)

    # Helper _store_item: the False branch (it already exists)
    def test_branch_helper_store_item_existing(self):
        self.check_edited()

    # Helper _is_duplicate_award: the loop never starts
    def test_branch_helper_no_other_qualifications(self):
        profile = {"id": "U1", "revision": 4, "qualifications": []}
        self.assertEqual(save(profile), SAVED)


if __name__ == "__main__":
    unittest.main()
