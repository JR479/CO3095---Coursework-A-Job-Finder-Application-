"""WHITE-BOX TEST: LOOP TESTING for US06 save_employment_record.
Technique: loop testing. Each loop is run with 0, 1, 2, a typical number
and many passes, and left early where it can exit early.
save_employment_record has no loop of its own, so the loops tested are
in the helpers it calls:
    Loop 1  for other in jobs (_is_duplicate_job). Exits early at the
            first duplicate.
    Loop 2  for record in records (find_by_id), looking for the job to
            edit. Exits early on a match.
    Loop 3  the while loop in next_id, looking for an id that is free."""
import unittest

from jobfinder import accounts

TODAY = "2026-12-14"
NO_JOB = "Error: there is no job with that id on your profile"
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


def make_jobs(count):
    """Jobs U1-J1 ... U1-JN at employers E1 ... EN."""
    return [make_job(id="U1-J%d" % n, employer="E%d" % n)
            for n in range(1, count + 1)]


def save_to(jobs, **changes):
    """Save one job to these jobs. Return (message, the jobs after)."""
    profile = {"id": "U1", "revision": 1, "jobs": jobs}
    return save(profile, **changes), profile["jobs"]


class TestDuplicateLoop(unittest.TestCase):
    """Loop 1: is the new job already on the profile?"""

    def check(self, count, duplicate_of, expected):
        message, jobs = save_to(make_jobs(count),
                                employer="E%d" % duplicate_of)
        self.assertEqual(message, expected)
        added = 0 if expected == DUPLICATE else 1
        self.assertEqual(len(jobs), count + added)

    def test_zero_passes(self):
        self.check(0, 1, "Job saved: Barista at E1")

    def test_one_pass_no_match(self):
        self.check(1, 2, "Job saved: Barista at E2")

    def test_one_pass_match(self):
        self.check(1, 1, DUPLICATE)

    def test_two_passes_match_on_first_leaves_early(self):
        self.check(2, 1, DUPLICATE)

    def test_two_passes_match_on_second(self):
        self.check(2, 2, DUPLICATE)

    def test_typical_passes_match_in_the_middle(self):
        self.check(5, 3, DUPLICATE)

    def test_many_passes_match_on_last(self):
        self.check(100, 100, DUPLICATE)

    def test_many_passes_no_match(self):
        self.check(100, 101, "Job saved: Barista at E101")


class TestFindJobLoop(unittest.TestCase):
    """Loop 2: find the job to edit."""

    def check_edited(self, count, number):
        """Only that one job is changed, wherever it is in the list."""
        message, jobs = save_to(make_jobs(count), id="U1-J%d" % number,
                                title="Manager")
        self.assertEqual(message, "Job saved: Manager at Corner Cafe")
        expected = make_jobs(count)
        expected[number - 1] = make_job(id="U1-J%d" % number,
                                        title="Manager")
        self.assertEqual(jobs, expected)

    def test_zero_passes(self):
        self.assertEqual(save_to([], id="U1-J1"), (NO_JOB, []))

    def test_one_pass_match(self):
        self.check_edited(1, 1)

    def test_one_pass_no_match(self):
        self.assertEqual(save_to(make_jobs(1), id="U1-J2"),
                         (NO_JOB, make_jobs(1)))

    def test_two_passes_match_on_first_leaves_early(self):
        self.check_edited(2, 1)

    def test_two_passes_match_on_second(self):
        self.check_edited(2, 2)

    def test_typical_passes_match_in_the_middle(self):
        self.check_edited(5, 3)

    def test_many_passes_match_on_last(self):
        self.check_edited(100, 100)

    def test_many_passes_no_match(self):
        self.assertEqual(save_to(make_jobs(100), id="U1-J101")[0], NO_JOB)


class TestNextIdLoop(unittest.TestCase):
    """Loop 3: count up until an id is free."""

    def check_new_id(self, taken, expected):
        jobs = [make_job(id="U1-J%d" % n, employer="E%d" % n)
                for n in taken]
        message, jobs = save_to(jobs)
        self.assertEqual(message, SAVED)
        self.assertEqual(jobs[-1]["id"], expected)

    def test_zero_passes_the_first_id_is_free(self):
        self.check_new_id([], "U1-J1")
        self.check_new_id([1, 2], "U1-J3")

    def test_one_pass(self):
        self.check_new_id([2], "U1-J3")

    def test_two_passes(self):
        self.check_new_id([3, 4], "U1-J5")

    def test_typical_passes(self):
        self.check_new_id([6, 7, 8, 9, 10], "U1-J11")

    def test_many_passes(self):
        self.check_new_id(range(101, 201), "U1-J201")


if __name__ == "__main__":
    unittest.main()
