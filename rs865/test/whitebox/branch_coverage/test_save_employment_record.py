"""WHITE-BOX TEST: BRANCH COVERAGE for US06 save_employment_record.
Technique: branch coverage. Every branch must be run at least once.
Each decision has two branches: True and False (the function carries
on). Decision numbers match the comments in jobfinder/accounts.py.
9 decisions give 18 branches, and 10 tests cover them:
    test_branch_all_decisions_false   False of 1 to 9 (a new past job)
    test_branch_1_true ... 9_true     True of decisions 1 to 9
Two more tests cover the branches of the helpers _store_item and
_is_duplicate_job.
Tool: python -m coverage run --branch"""
import unittest

from jobfinder import accounts

TODAY = "2026-12-14"
NO_JOB = "Error: there is no job with that id on your profile"
BLANK = "Error: the employer and the job title are both needed"
BAD_START = "Error: the start date must be a real date (YYYY-MM-DD)"
FUTURE_START = "Error: the start date is in the future"
CURRENT_END = "Error: a current job cannot have an end date"
NEEDS_END = "Error: a past job needs an end date (YYYY-MM-DD)"
END_FIRST = "Error: the end date is before the start date"
FUTURE_END = "Error: a past job cannot end in the future"
DUPLICATE = "Error: this job is already on your profile"
SAVED = "Job saved: Barista at Corner Cafe"


def make_profile():
    """A profile with one past job (U1-J1) and one current job (U1-J2)."""
    return {"id": "U1", "revision": 4, "jobs": [
        {"id": "U1-J1", "employer": "City Library", "title": "Assistant",
         "start_date": "2023-06-01", "end_date": "2024-05-31",
         "current": False},
        {"id": "U1-J2", "employer": "DataWorks", "title": "Intern",
         "start_date": "2024-07-01", "end_date": "", "current": True}]}


def make_job(**changes):
    """A valid new past job, with any changes given."""
    job = {"id": "", "employer": "Corner Cafe", "title": "Barista",
           "start_date": "2025-01-10", "end_date": "2025-06-30",
           "current": False}
    job.update(changes)
    return job


def save(profile, **changes):
    return accounts.save_employment_record(profile, make_job(**changes),
                                           TODAY)

SAME = {"employer": "City Library", "title": "Assistant",
        "start_date": "2023-06-01"}       # the same job as U1-J1


class TestJobBranchCoverage(unittest.TestCase):

    def check_refused(self, message, **changes):
        """The message is right, and the profile was not changed."""
        profile = make_profile()
        self.assertEqual(save(profile, **changes), message)
        self.assertEqual(profile, make_profile())

    def check_added(self, **changes):
        """The job is added at the end, and the other jobs are kept."""
        profile = make_profile()
        job = make_job(**changes)
        self.assertEqual(save(profile, **changes),
                         "Job saved: " + job["title"] + " at "
                         + job["employer"])
        job["id"] = "U1-J3"
        self.assertEqual(profile["jobs"], make_profile()["jobs"] + [job])
        self.assertEqual(profile["revision"], 5)

    def check_edited(self, **changes):
        """Job U1-J1 is replaced where it stands, and nothing is added."""
        profile = make_profile()
        self.assertEqual(save(profile, id="U1-J1", **changes), SAVED)
        self.assertEqual(profile["jobs"], [
            make_job(id="U1-J1", **changes), make_profile()["jobs"][1]])
        self.assertEqual(profile["revision"], 5)

    def test_branch_all_decisions_false(self):
        self.check_added()

    def test_branch_1_true(self):
        self.check_refused(NO_JOB, id="U1-J9")

    def test_branch_2_true(self):
        self.check_refused(BLANK, employer="")

    def test_branch_3_true(self):
        self.check_refused(BAD_START, start_date="2025-02-30")

    def test_branch_4_true(self):
        self.check_refused(FUTURE_START, start_date="2027-03-01")

    def test_branch_5_true(self):
        self.check_refused(CURRENT_END, current=True)

    def test_branch_6_true(self):
        self.check_refused(NEEDS_END, end_date="")

    def test_branch_7_true(self):
        self.check_refused(END_FIRST, end_date="2024-06-30")

    def test_branch_8_true(self):
        self.check_refused(FUTURE_END, end_date="2027-06-30")

    def test_branch_9_true(self):
        self.check_refused(DUPLICATE, **SAME)

    # Helper _store_item: the False branch (the job already exists)
    def test_branch_helper_store_item_existing_job(self):
        self.check_edited()

    # Helper _is_duplicate_job: the loop never starts
    def test_branch_helper_no_other_jobs(self):
        profile = {"id": "U1", "revision": 4, "jobs": []}
        self.assertEqual(save(profile), SAVED)


if __name__ == "__main__":
    unittest.main()
