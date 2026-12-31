"""WHITE-BOX TEST: SYMBOLIC EXECUTION for US06 save_employment_record.

Technique: symbolic execution (research component).
The function is run on SYMBOLS instead of real values:
    i = job id, J = the jobs on the profile, m = employer, t = title,
    s = start date, e = end date, u = is it a current job, d = today.
At every `if` the run splits in two, and each branch adds a condition to
the PATH CONDITION (PC). Solving a PC gives real inputs for that path. A
PC with no solution is an INFEASIBLE path.

The decisions (predicates), in order:
    P1  i != "" and i is not in J    P6  not u and e is not a real date
    P2  m is blank or t is blank     P7  not u and e < s
    P3  s is not a real date         P8  not u and e > d
    P4  s > d                        P9  a job in J has the same m, t, s
    P5  u and e != ""                N   i == "" (in _store_item)
P5 to P8 all depend on u, so the tree is drawn with u as one split.

SYMBOLIC TREE (T = true, F = false):

    P1 --T--> L1  no such job
     F
    P2 --T--> L2  employer or title blank
     F
    P3 --T--> L3  start is not a real date
     F
    P4 --T--> L4  start in the future
     F
    u ---T--> ROUTE C (current job)
     |          P5 --T--> L5   current job with an end date
     |           F
     |          P9 --T--> L9C  duplicate
     |           F
     |          N ---T--> L10C new job added
     |           F
     |               L11C  job updated
     F
    ROUTE P (past job)
                P6 --T--> L6   no real end date
                 F
                P7 --T--> L7   end before start
                 F
                P8 --T--> L8   end in the future
                 F
                P9 --T--> L9P  duplicate
                 F
                N ---T--> L10P new job added
                 F
                     L11P  job updated

PATH CONDITIONS AND SOLVED VALUES. A = not P1, not P2, not P3, not P4.
    PC1   = P1                              i = "U1-J9"
    PC2   = not P1 and P2                   m = ""
    PC3   = not P1, not P2 and P3           s = "2025-02-30"
    PC4   = not P1 to P3 and P4             s = "2027-03-01"
    PC5   = A, u and P5                     e = "2025-06-30"
    PC9C  = A, u, not P5 and P9             e = "", m, t, s of U1-J1
    PC10C = A, u, not P5, not P9 and N      e = "", i = ""
    PC11C = A, u, not P5, not P9, not N     e = "", i = "U1-J1"
    PC6   = A, not u and P6                 e = ""
    PC7   = A, not u, not P6 and P7         s = 2025-01-10, e = 2024-06-30
    PC8   = A, not u, not P6, P7 and P8     e = "2027-06-30"
    PC9P  = A, not u, not P6 to P8 and P9   m, t, s of U1-J1
    PC10P = A, not u, not P6 to P9 and N    i = ""
    PC11P = A, not u, not P6 to P9, not N   i = "U1-J1"

14 paths. INFEASIBLE:
    P5 with P6, P7 or P8: P5 needs u, the other three need not u.
    P7 and P8 together: e < s and e > d give s > d, but not P4 says
    s <= d.

Each test checks that the solved inputs follow the planned path, then
runs the function on them."""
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


# leaf: (changes to a valid new past job, expected message)
PATHS = {
    "L1": ({"id": "U1-J9"}, NO_JOB),
    "L2": ({"employer": ""}, BLANK),
    "L3": ({"start_date": "2025-02-30"}, BAD_START),
    "L4": ({"start_date": "2027-03-01"}, FUTURE_START),
    "L5": ({"current": True}, CURRENT_END),
    "L9C": (dict(CURRENT, **SAME), DUPLICATE),
    "L10C": (CURRENT, SAVED),
    "L11C": (dict(CURRENT, id="U1-J1"), SAVED),
    "L6": ({"end_date": ""}, NEEDS_END),
    "L7": ({"end_date": "2024-06-30"}, END_FIRST),
    "L8": ({"end_date": "2027-06-30"}, FUTURE_END),
    "L9P": (SAME, DUPLICATE),
    "L10P": ({}, SAVED),
    "L11P": ({"id": "U1-J1"}, SAVED),
}


class TestJobSymbolicExecution(unittest.TestCase):

    def run_path(self, leaf, true_ones):
        changes, expected = PATHS[leaf]
        # the solved inputs must follow this leaf's path condition
        path = trace(make_job(**changes))
        self.assertEqual([name for name, value in path if value],
                         true_ones, leaf)
        self.assertEqual(save(make_profile(), **changes), expected)

    def test_path_L1_PC1(self):
        self.run_path("L1", ["P1"])

    def test_path_L2_PC2(self):
        self.run_path("L2", ["P2"])

    def test_path_L3_PC3(self):
        self.run_path("L3", ["P3"])

    def test_path_L4_PC4(self):
        self.run_path("L4", ["P4"])

    def test_path_L5_PC5(self):
        self.run_path("L5", ["U", "P5"])

    def test_path_L9C_PC9C(self):
        self.run_path("L9C", ["U", "P9"])

    def test_path_L10C_PC10C(self):
        self.run_path("L10C", ["U", "N"])

    def test_path_L11C_PC11C(self):
        self.run_path("L11C", ["U"])

    def test_path_L6_PC6(self):
        self.run_path("L6", ["P6"])

    def test_path_L7_PC7(self):
        self.run_path("L7", ["P7"])

    def test_path_L8_PC8(self):
        self.run_path("L8", ["P8"])

    def test_path_L9P_PC9P(self):
        self.run_path("L9P", ["P9"])

    def test_path_L10P_PC10P(self):
        self.run_path("L10P", ["N"])

    def test_path_L11P_PC11P(self):
        self.run_path("L11P", [])

    def test_fourteen_different_paths(self):
        self.assertEqual(len({tuple(trace(make_job(**changes)))
                              for changes, _ in PATHS.values()}), 14)

    def test_infeasible_P7_and_P8(self):
        # try many ends for the latest start that P4 allows (today)
        for end in ["2026-12-13", "2026-12-14", "2026-12-15"]:
            self.assertFalse(end < TODAY and end > TODAY)
            message = save(make_profile(), start_date=TODAY, end_date=end)
            self.assertIn(message, [END_FIRST, SAVED, FUTURE_END])


if __name__ == "__main__":
    unittest.main()
