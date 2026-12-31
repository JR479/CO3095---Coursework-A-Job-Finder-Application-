"""WHITE-BOX TEST: CONCOLIC TESTING for US06 save_employment_record.

Technique: concolic testing (CONCrete + symbOLIC; research component).
The function is run on REAL values while the path condition is recorded.
To find a new path, one condition of an earlier run is negated, the new
conditions are solved for fresh values, and the function is run again.
Values that are not part of the change stay as they were.

The decisions, in the order the code reaches them:
    P1  no job has the id given      P6  a past job has no real end
    P2  employer or title is blank   P7  the end is before the start
    P3  the start is not a date      P8  the end is after today
    P4  the start is after today     P9  the job is a duplicate
    U   it is a current job          N   it is a new job
    P5  a current job has an end

Run 1 is the seed, a new current job:
    not P1, not P2, not P3, not P4, U, not P5, not P9, N

    run  from  negated  solved change
    ---  ----  -------  -------------------------------------------
     1   seed  none     new current job, everything valid
     2    1    N        id = "U1-J1"
     3    1    P9       employer, title and start of job U1-J1
     4    1    P5       end date = 2025-06-30
     5    1    U        current = False (the end is still "", so P6)
     6    1    P4       start date = 2027-03-01
     7    1    P3       start date = 2025-02-30
     8    1    P2       employer = ""
     9    1    P1       id = "U1-J9"
    10    5    P6       end date = 2025-06-30 (reaches P7 to N)
    11   10    N        id = "U1-J1"
    12   10    P9       employer, title and start of job U1-J1
    13   10    P8       end date = 2027-06-30
    14   10    P7       end date = 2024-06-30

Negating U opened the four checks for past jobs, which the seed could
never reach. 14 runs, 14 different paths, and nothing left to negate.

Each test checks the message, and that the path changed as planned: the
decisions before the negated one stay the same and the negated one
flips."""
import unittest
from datetime import date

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


def is_real_date(text):
    try:
        return date.fromisoformat(text).isoformat() == text
    except ValueError:
        return False


def trace(job):
    """The decisions a run goes through, as [(name, value), ...].

    Worked out from the inputs alone (not from the function).
    """
    others = [other for other in make_profile()["jobs"]
              if other["id"] != job["id"]]
    ids = [other["id"] for other in make_profile()["jobs"]]
    start, end = job["start_date"], job["end_date"]
    path = []
    for name, value in [
            ("P1", job["id"] != "" and job["id"] not in ids),
            ("P2", not job["employer"].strip() or not job["title"].strip()),
            ("P3", not is_real_date(start)),
            ("P4", start > TODAY)]:
        path.append((name, value))
        if value:
            return path
    path.append(("U", job["current"]))
    if job["current"]:
        checks = [("P5", end != "")]
    else:
        checks = [("P6", not is_real_date(end)), ("P7", end < start),
                  ("P8", end > TODAY)]
    checks.append(("P9", any(
        [other[key].lower() for key in SAME]
        == [job[key].lower() for key in SAME] for other in others)))
    for name, value in checks:
        path.append((name, value))
        if value:
            return path
    path.append(("N", job["id"] == ""))
    return path


# run: (parent run, negated decision, changes, expected message)
RUNS = {
    1: (None, None, CURRENT, SAVED),
    2: (1, "N", dict(CURRENT, id="U1-J1"), SAVED),
    3: (1, "P9", dict(CURRENT, **SAME), DUPLICATE),
    4: (1, "P5", {"current": True}, CURRENT_END),
    5: (1, "U", {"end_date": ""}, NEEDS_END),
    6: (1, "P4", dict(CURRENT, start_date="2027-03-01"), FUTURE_START),
    7: (1, "P3", dict(CURRENT, start_date="2025-02-30"), BAD_START),
    8: (1, "P2", dict(CURRENT, employer=""), BLANK),
    9: (1, "P1", dict(CURRENT, id="U1-J9"), NO_JOB),
    10: (5, "P6", {}, SAVED),
    11: (10, "N", {"id": "U1-J1"}, SAVED),
    12: (10, "P9", SAME, DUPLICATE),
    13: (10, "P8", {"end_date": "2027-06-30"}, FUTURE_END),
    14: (10, "P7", {"end_date": "2024-06-30"}, END_FIRST),
}


def path_of(number):
    return trace(make_job(**RUNS[number][2]))


class TestJobConcolic(unittest.TestCase):

    def check_run(self, number):
        parent, negated, changes, expected = RUNS[number]
        path = path_of(number)
        if parent is not None:
            before = path_of(parent)
            position = [name for name, _ in before].index(negated)
            self.assertEqual(path[:position], before[:position])
            self.assertEqual(path[position],
                             (negated, not before[position][1]))
        self.assertEqual(save(make_profile(), **changes), expected)

    def test_run_01_seed_new_current_job(self):
        self.check_run(1)
        self.assertEqual([name for name, value in path_of(1) if value],
                         ["U", "N"])

    def test_run_02_negate_N_from_run_1(self):
        self.check_run(2)

    def test_run_03_negate_P9_from_run_1(self):
        self.check_run(3)

    def test_run_04_negate_P5_from_run_1(self):
        self.check_run(4)

    def test_run_05_negate_U_from_run_1(self):
        self.check_run(5)

    def test_run_06_negate_P4_from_run_1(self):
        self.check_run(6)

    def test_run_07_negate_P3_from_run_1(self):
        self.check_run(7)

    def test_run_08_negate_P2_from_run_1(self):
        self.check_run(8)

    def test_run_09_negate_P1_from_run_1(self):
        self.check_run(9)

    def test_run_10_negate_P6_from_run_5(self):
        self.check_run(10)

    def test_run_11_negate_N_from_run_10(self):
        self.check_run(11)

    def test_run_12_negate_P9_from_run_10(self):
        self.check_run(12)

    def test_run_13_negate_P8_from_run_10(self):
        self.check_run(13)

    def test_run_14_negate_P7_from_run_10(self):
        self.check_run(14)

    def test_fourteen_runs_reach_fourteen_paths(self):
        self.assertEqual(len({tuple(path_of(n)) for n in RUNS}), 14)


if __name__ == "__main__":
    unittest.main()
