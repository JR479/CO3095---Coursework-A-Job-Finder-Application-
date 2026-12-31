"""WHITE-BOX TEST: CONDITION TESTING for US06 save_employment_record.
Technique: condition testing. Every condition must be True at least once
and False at least once. Where a decision joins conditions with `and` or
`or`, each part is tested on its own.
Conditions in save_employment_record (jobfinder/accounts.py):
    C1a an id was given            C1b no job has that id       (and)
    C2a the employer is blank      C2b the title is blank       (or)
    C3  the start date is not a real date
    C4  the start date is after today
    C5a the job is current         C5b an end date was given    (and)
    C6a the job is not current     C6b the end is not real      (and)
    C7a the job is not current     C7b the end is before start  (and)
    C8a the job is not current     C8b the end is after today   (and)
    C9  _is_duplicate_job(jobs, job)
Conditions in the helper _is_duplicate_job, all joined by `and`:
    D1  another id    D2  same employer    D3  same title
    D4  same start date
Condition in the helper _store_item:
    S1  existing is None"""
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

CURRENT = {"current": True, "end_date": ""}
SAME = {"employer": "City Library", "title": "Assistant",
        "start_date": "2023-06-01"}       # the same job as U1-J1


class TestJobConditions(unittest.TestCase):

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

    # Decision 1: C1a and C1b
    def test_c1a_false_new_job_s1_true(self):
        self.check_added()

    def test_c1a_true_c1b_false_job_exists_s1_false(self):
        self.check_edited()

    def test_c1a_true_c1b_true_no_such_job(self):
        self.check_refused(NO_JOB, id="U1-J9")

    # Decision 2: C2a or C2b
    def test_c2a_true_no_employer(self):
        self.check_refused(BLANK, employer="")

    def test_c2a_false_c2b_true_no_title(self):
        self.check_refused(BLANK, title="")

    # C3 and C4 (both False in every test that saves a job)
    def test_c3_true_start_is_not_a_date(self):
        self.check_refused(BAD_START, start_date="soon")

    def test_c4_true_start_after_today(self):
        self.check_refused(FUTURE_START, start_date="2026-12-15")

    # Decision 5: C5a and C5b
    def test_c5a_true_c5b_true_current_with_an_end(self):
        self.check_refused(CURRENT_END, current=True)

    def test_c5a_true_c5b_false_current_without_an_end(self):
        # C6a, C7a and C8a are False here too
        self.check_added(**CURRENT)

    def test_c5a_false_c5b_true_past_with_an_end(self):
        # C6a, C7a and C8a are True, and C6b, C7b and C8b are False
        self.check_added(end_date="2025-06-30")

    # Decisions 6 to 8: the second condition True
    def test_c6b_true_past_without_a_real_end(self):
        self.check_refused(NEEDS_END, end_date="")

    def test_c7b_true_end_before_start(self):
        self.check_refused(END_FIRST, end_date="2025-01-09")

    def test_c8b_true_end_after_today(self):
        self.check_refused(FUTURE_END, end_date="2026-12-15")

    # Decision 9, through the parts of _is_duplicate_job
    def test_c9_true_d1_to_d4_true(self):
        self.check_refused(DUPLICATE, **SAME)

    def test_c9_false_d1_false_the_job_itself(self):
        profile = make_profile()
        self.assertEqual(save(profile, id="U1-J1", **SAME),
                         "Job saved: Assistant at City Library")

    def test_c9_false_d2_false_other_employer(self):
        self.check_added(**dict(SAME, employer="Corner Cafe"))

    def test_c9_false_d3_false_other_title(self):
        self.check_added(**dict(SAME, title="Barista"))

    def test_c9_false_d4_false_other_start_date(self):
        self.check_added(**dict(SAME, start_date="2023-06-02"))


if __name__ == "__main__":
    unittest.main()
