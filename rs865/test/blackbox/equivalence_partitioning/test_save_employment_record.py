"""BLACK-BOX TEST: EQUIVALENCE PARTITIONING for US06
save_employment_record.
Technique: equivalence partitioning. Inputs are split into
classes that the function treats the same. One test per class, and only
one input is invalid at a time. V = valid class, I = invalid class."""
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


class TestJobValidClasses(unittest.TestCase):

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

    def test_V1_new_past_job(self):
        self.check_added()

    def test_V2_new_current_job(self):
        self.check_added(**CURRENT)

    def test_V3_edit_a_job(self):
        self.check_edited()

    def test_V4_edit_a_past_job_into_a_current_one(self):
        self.check_edited(**CURRENT)

    def test_V5_first_job_on_an_empty_profile(self):
        profile = {"id": "U7", "revision": 1, "jobs": []}
        self.assertEqual(save(profile), SAVED)
        self.assertEqual(profile["jobs"], [make_job(id="U7-J1")])

    def test_V6_job_that_overlaps_another_job(self):
        self.check_added(start_date="2024-01-01", end_date="2024-12-31")

    def test_V7_same_employer_and_title_at_a_later_date(self):
        self.check_added(employer="City Library", title="Assistant")

    def test_V8_save_an_edited_job_without_changing_its_name(self):
        # a job is not a duplicate of itself
        profile = make_profile()
        self.assertEqual(save(profile, id="U1-J1", **SAME),
                         "Job saved: Assistant at City Library")
        self.assertEqual(profile["jobs"][0]["end_date"], "2025-06-30")
        self.assertEqual(len(profile["jobs"]), 2)


class TestJobInvalidClasses(unittest.TestCase):

    def check_refused(self, message, **changes):
        """The message is right, and the profile was not changed."""
        profile = make_profile()
        self.assertEqual(save(profile, **changes), message)
        self.assertEqual(profile, make_profile())

    def test_I1_id_not_on_the_profile(self):
        self.check_refused(NO_JOB, id="U1-J9")

    def test_I2_employer_empty(self):
        self.check_refused(BLANK, employer="")

    def test_I3_title_empty(self):
        self.check_refused(BLANK, title="")

    def test_I4_employer_only_spaces(self):
        self.check_refused(BLANK, employer="   ")

    def test_I5_start_date_empty(self):
        self.check_refused(BAD_START, start_date="")

    def test_I6_start_date_is_not_a_date(self):
        self.check_refused(BAD_START, start_date="last June")

    def test_I7_start_date_in_the_wrong_order(self):
        self.check_refused(BAD_START, start_date="10-01-2025")

    def test_I8_start_date_does_not_exist(self):
        self.check_refused(BAD_START, start_date="2025-02-30")

    def test_I9_start_date_in_the_future(self):
        self.check_refused(FUTURE_START, start_date="2027-03-01")

    def test_I10_current_job_with_an_end_date(self):
        self.check_refused(CURRENT_END, current=True)

    def test_I11_past_job_without_an_end_date(self):
        self.check_refused(NEEDS_END, end_date="")

    def test_I12_end_date_does_not_exist(self):
        self.check_refused(NEEDS_END, end_date="2025-06-31")

    def test_I13_end_date_before_the_start(self):
        self.check_refused(END_FIRST, end_date="2024-06-30")

    def test_I14_end_date_in_the_future(self):
        self.check_refused(FUTURE_END, end_date="2027-06-30")

    def test_I15_duplicate_of_another_job(self):
        self.check_refused(DUPLICATE, **SAME)

    def test_I16_edited_into_a_copy_of_another_job(self):
        self.check_refused(DUPLICATE, id="U1-J2", **SAME)


class TestJobWhichMessageWins(unittest.TestCase):
    """Two invalid classes at once: the earlier check answers."""

    def check_refused(self, message, **changes):
        """The message is right, and the profile was not changed."""
        profile = make_profile()
        self.assertEqual(save(profile, **changes), message)
        self.assertEqual(profile, make_profile())

    def test_unknown_id_before_blank_employer(self):
        self.check_refused(NO_JOB, id="U1-J9", employer="")

    def test_blank_title_before_bad_start_date(self):
        self.check_refused(BLANK, title="", start_date="")

    def test_future_start_before_end_before_start(self):
        self.check_refused(FUTURE_START, start_date="2027-03-01")

    def test_end_before_start_before_duplicate(self):
        self.check_refused(END_FIRST, end_date="2023-01-01", **SAME)


if __name__ == "__main__":
    unittest.main()
