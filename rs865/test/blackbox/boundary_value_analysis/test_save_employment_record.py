"""BLACK-BOX TEST: BOUNDARY VALUE ANALYSIS for US06
save_employment_record.
Technique: boundary value analysis. Tests sit just below, on
and just above each edge: today (2026-12-14), the start date, the real
days in a month, the length of a name, and the first and last job on
the profile. B = boundary."""
import unittest

from jobfinder import accounts

TODAY = "2026-12-14"
NO_JOB = "Error: there is no job with that id on your profile"
BLANK = "Error: the employer and the job title are both needed"
BAD_START = "Error: the start date must be a real date (YYYY-MM-DD)"
FUTURE_START = "Error: the start date is in the future"
NEEDS_END = "Error: a past job needs an end date (YYYY-MM-DD)"
END_FIRST = "Error: the end date is before the start date"
FUTURE_END = "Error: a past job cannot end in the future"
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


class TestJobBoundaries(unittest.TestCase):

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

    # Edge: the start date can be today at the latest
    def test_B1_start_yesterday(self):
        self.check_added(start_date="2026-12-13", **CURRENT)

    def test_B2_start_today(self):
        self.check_added(start_date="2026-12-14", **CURRENT)

    def test_B3_start_tomorrow(self):
        self.check_refused(FUTURE_START, start_date="2026-12-15", **CURRENT)

    # Edge: the end date can be the same day as the start at the earliest
    def test_B4_end_one_day_before_the_start(self):
        self.check_refused(END_FIRST, end_date="2025-01-09")

    def test_B5_end_same_day_as_the_start(self):
        self.check_added(end_date="2025-01-10")

    def test_B6_end_one_day_after_the_start(self):
        self.check_added(end_date="2025-01-11")

    # Edge: the end date can be today at the latest
    def test_B7_end_yesterday(self):
        self.check_added(end_date="2026-12-13")

    def test_B8_end_today(self):
        self.check_added(end_date="2026-12-14")

    def test_B9_end_tomorrow(self):
        self.check_refused(FUTURE_END, end_date="2026-12-15")

    def test_B10_start_and_end_both_today(self):
        self.check_added(start_date=TODAY, end_date=TODAY)

    # Edge: the days and months that exist
    def test_B11_first_and_last_day_that_exist(self):
        for date in ["2025-01-01", "2025-01-31", "2025-04-30",
                     "2025-02-28", "2024-02-29", "2024-12-31"]:
            with self.subTest(date=date):
                self.check_added(start_date=date)

    def test_B12_one_day_outside_the_month(self):
        for date in ["2025-01-00", "2025-01-32", "2025-04-31",
                     "2025-02-29", "2024-02-30"]:
            with self.subTest(date=date):
                self.check_refused(BAD_START, start_date=date)

    def test_B13_month_0_and_month_13(self):
        for date in ["2025-00-10", "2025-13-10"]:
            with self.subTest(date=date):
                self.check_refused(BAD_START, start_date=date)
                self.check_refused(NEEDS_END, end_date=date)

    def test_B14_one_character_missing_or_extra(self):
        for date in ["2025-1-10", "2025-01-1", "2025-01-100", "025-01-10",
                     "2025-01-10 "]:
            with self.subTest(date=date):
                self.check_refused(BAD_START, start_date=date)

    # Edge: a name needs at least one character that is not a space
    def test_B15_name_length_0_and_one_space(self):
        for text in ["", " "]:
            with self.subTest(text=text):
                self.check_refused(BLANK, employer=text)
                self.check_refused(BLANK, title=text)

    def test_B16_name_length_1(self):
        self.check_added(employer="X", title="Y")

    def test_B17_very_long_name(self):
        self.check_added(employer="X" * 5000)

    # Edge: the first and last job on the profile
    def test_B18_ids_just_outside_the_list(self):
        for job_id in ["U1-J0", "U1-J3"]:
            with self.subTest(job_id=job_id):
                self.check_refused(NO_JOB, id=job_id)

    def test_B19_edit_the_first_and_the_last_job(self):
        for index, job_id in enumerate(["U1-J1", "U1-J2"]):
            with self.subTest(job_id=job_id):
                profile = make_profile()
                self.assertEqual(save(profile, id=job_id), SAVED)
                self.assertEqual(profile["jobs"][index],
                                 make_job(id=job_id))

    # Edge: one small difference means it is not a duplicate
    def test_B20_duplicate_except_for_one_day(self):
        self.check_added(**dict(SAME, start_date="2023-05-31"))
        self.check_added(**dict(SAME, start_date="2023-06-02"))

    def test_B21_duplicate_except_for_one_letter(self):
        self.check_added(**dict(SAME, employer="City Librar"))
        self.check_added(**dict(SAME, title="Assistants"))


if __name__ == "__main__":
    unittest.main()
