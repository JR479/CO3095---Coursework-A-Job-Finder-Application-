"""BLACK-BOX TEST: CATEGORY PARTITION for US06 save_employment_record.
Technique: category partition. The categories, choices and constraints
are in save_employment_record_spec.txt. TSLgenerator turned them into 19
test frames (save_employment_record_frames.tsl). Each test below is one
frame, named by its Test Case number. Constraints used: [error],
[single], [property], [if]."""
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


class TestJobCategoryPartition(unittest.TestCase):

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

    # Frames 1 to 3: which job, employer and title
    def test_frame_01_id_not_on_the_profile(self):
        self.check_refused(NO_JOB, id="U1-J9")

    def test_frame_02_employer_blank(self):
        self.check_refused(BLANK, employer=" ")

    def test_frame_03_title_blank(self):
        self.check_refused(BLANK, title=" ")

    # Frames 4 to 6: start date
    def test_frame_04_start_today(self):
        self.check_added(start_date=TODAY, **CURRENT)

    def test_frame_05_start_not_a_real_date(self):
        self.check_refused(BAD_START, start_date="2025-02-30")

    def test_frame_06_start_after_today(self):
        self.check_refused(FUTURE_START, start_date="2027-03-01")

    # Frames 7 to 13: end date
    def test_frame_07_end_same_day_as_the_start(self):
        self.check_added(end_date="2025-01-10")

    def test_frame_08_end_today(self):
        self.check_added(end_date=TODAY)

    def test_frame_09_end_given_for_a_current_job(self):
        self.check_refused(CURRENT_END, current=True)

    def test_frame_10_end_blank_for_a_past_job(self):
        self.check_refused(NEEDS_END, end_date="")

    def test_frame_11_end_not_a_real_date(self):
        self.check_refused(NEEDS_END, end_date="2025-06-31")

    def test_frame_12_end_before_the_start(self):
        self.check_refused(END_FIRST, end_date="2024-06-30")

    def test_frame_13_end_after_today(self):
        self.check_refused(FUTURE_END, end_date="2027-06-30")

    # Frames 14 and 15: duplicates
    def test_frame_14_same_employer_title_and_start(self):
        self.check_refused(DUPLICATE, **SAME)

    def test_frame_15_the_same_in_other_letter_case(self):
        self.check_refused(DUPLICATE, employer="CITY library",
                           title="aSSISTANT", start_date="2023-06-01")

    # Frames 16 to 19: every choice is valid
    def test_frame_16_new_current_job(self):
        self.check_added(**CURRENT)

    def test_frame_17_new_past_job(self):
        self.check_added()

    def test_frame_18_edit_into_a_current_job(self):
        self.check_edited(**CURRENT)

    def test_frame_19_edit_into_a_past_job(self):
        self.check_edited()


if __name__ == "__main__":
    unittest.main()
