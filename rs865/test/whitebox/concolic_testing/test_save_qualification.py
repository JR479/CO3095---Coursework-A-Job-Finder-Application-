"""WHITE-BOX TEST: CONCOLIC TESTING for US07 save_qualification.

Technique: concolic testing (CONCrete + symbOLIC; research component).
The function is run on REAL values while the path condition is recorded.
To find a new path, one condition of an earlier run is negated, the new
conditions are solved for fresh values, and the function is run again.
Values that are not part of the change stay as they were.

The decisions, in the order the code reaches them:
    P0  nothing has the id given     P6c ongoing with an expiry date
    P1  the title is blank           X   an expiry date was given
    P2  the start is not a date      P7  the type cannot expire
    C   it is completed              P8  the expiry is not a date
    P3  the award is not a date      P8b the expiry is before the award
    P4  the award is before start    P9  it is a duplicate
    P5  the award is after today     N   it is new
    P6a ongoing with a result
    P6b ongoing with an award date

Run 1 is the seed, a new ongoing course:
    not P0, not P1, not P2, not C, not P6a, not P6b, not P6c, not X,
    not P9, N

    run  from  negated  solved change
    ---  ----  -------  -------------------------------------------
     1   seed  none     new ongoing course, everything valid
     2    1    N        id = "U1-Q1"
     3    1    P9       title of the ongoing course U1-Q2
     -    1    X        NO SOLUTION: not P6c already says there is no
                        expiry date
     4    1    P6c      expiry date = 2028-06-30
     5    1    P6b      award date = 2025-06-30
     6    1    P6a      result = "Pass"
     7    1    C        status = completed (the award is still "", so P3)
     8    1    P2       start date = 2025-02-30
     9    1    P1       title = ""
    10    1    P0       id = "U1-Q9"
    11    7    P3       award date = 2025-06-30 (reaches P4 to N)
    12   11    N        id = "U1-Q1"
    13   11    P9       title and award date of U1-Q1
    14   11    X        expiry date = 2028-06-30 (reaches P7 to P8b)
    15   11    P5       award date = 2027-06-30
    16   11    P4       award date = 2024-06-30
    17   14    N        id = "U1-Q1"
    18   14    P9       title and award date of U1-Q1
    19   14    P8b      expiry date = 2025-03-01
    20   14    P8       expiry date = "soon"
    21   14    P7       type = degree

21 runs, 21 different paths, one negation with no solution, and nothing
left to negate.

Each test checks the message, and that the path changed as planned: the
decisions before the negated one stay the same and the negated one
flips."""
import unittest
from datetime import date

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


def is_real_date(text):
    try:
        return date.fromisoformat(text).isoformat() == text
    except ValueError:
        return False


def trace(item):
    """The decisions a run goes through, as [(name, value), ...].

    Worked out from the inputs alone (not from the function).
    """
    stored = make_profile()["qualifications"]
    start, award = item["start_date"], item["award_date"]
    expiry, completed = item["expiry_date"], item["status"] == "completed"
    same = [other for other in stored if other["id"] != item["id"]
            and other["title"].lower() == item["title"].lower()
            and other["award_date"] == award]
    checks = [
        ("P0", item["id"] not in [""] + [q["id"] for q in stored]),
        ("P1", item["title"].strip() == ""),
        ("P2", not is_real_date(start)),
        ("C", completed)]
    if completed:
        checks += [("P3", not is_real_date(award)), ("P4", award < start),
                   ("P5", award > TODAY)]
    else:
        checks += [("P6a", item["result"].strip() != ""),
                   ("P6b", award != ""), ("P6c", expiry != "")]
    checks.append(("X", expiry != ""))
    if expiry != "":
        checks += [("P7", item["type"] not in ["certificate", "licence"]),
                   ("P8", not is_real_date(expiry)),
                   ("P8b", expiry < award)]
    checks += [("P9", same != []), ("N", item["id"] == "")]
    path = []
    for name, value in checks:
        path.append((name, value))
        if value and name.startswith("P"):
            break
    return path


DONE = {"status": "completed", "award_date": "", "result": ""}
AWARD = {"award_date": "2025-06-30", "result": ""}
LATER = dict(AWARD, expiry_date="2028-06-30")
SEED_COPY = dict(COPY, result="")

# run: (parent run, negated decision, changes, expected message)
RUNS = {
    1: (None, None, ONGOING, SAVED),
    2: (1, "N", dict(ONGOING, id="U1-Q1"), SAVED),
    3: (1, "P9", dict(ONGOING, title="Data Science"), DUPLICATE),
    4: (1, "P6c", dict(ONGOING, expiry_date="2028-06-30"), STILL_ONGOING),
    5: (1, "P6b", dict(ONGOING, award_date="2025-06-30"), STILL_ONGOING),
    6: (1, "P6a", dict(ONGOING, result="Pass"), STILL_ONGOING),
    7: (1, "C", DONE, NO_AWARD),
    8: (1, "P2", dict(ONGOING, start_date="2025-02-30"), BAD_START),
    9: (1, "P1", dict(ONGOING, title=""), NO_TITLE),
    10: (1, "P0", dict(ONGOING, id="U1-Q9"), NO_ITEM),
    11: (7, "P3", AWARD, SAVED),
    12: (11, "N", dict(AWARD, id="U1-Q1"), SAVED),
    13: (11, "P9", SEED_COPY, DUPLICATE),
    14: (11, "X", LATER, SAVED),
    15: (11, "P5", dict(AWARD, award_date="2027-06-30"), FUTURE_AWARD),
    16: (11, "P4", dict(AWARD, award_date="2024-06-30"), AWARD_FIRST),
    17: (14, "N", dict(LATER, id="U1-Q1"), SAVED),
    18: (14, "P9", dict(SEED_COPY, expiry_date="2028-06-30"), DUPLICATE),
    19: (14, "P8b", dict(AWARD, expiry_date="2025-03-01"), EXPIRY_FIRST),
    20: (14, "P8", dict(AWARD, expiry_date="soon"), BAD_EXPIRY),
    21: (14, "P7", dict(LATER, type="degree"), NO_EXPIRY),
}


def path_of(number):
    return trace(make_item(**RUNS[number][2]))


class TestQualificationConcolic(unittest.TestCase):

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

    def test_run_01_seed_new_ongoing_course(self):
        self.check_run(1)
        self.assertEqual([name for name, value in path_of(1) if value],
                         ["N"])

    def test_run_02_negate_N_from_run_1(self):
        self.check_run(2)

    def test_run_03_negate_P9_from_run_1(self):
        self.check_run(3)

    def test_run_04_negate_P6c_from_run_1(self):
        self.check_run(4)

    def test_run_05_negate_P6b_from_run_1(self):
        self.check_run(5)

    def test_run_06_negate_P6a_from_run_1(self):
        self.check_run(6)

    def test_run_07_negate_C_from_run_1(self):
        self.check_run(7)

    def test_run_08_negate_P2_from_run_1(self):
        self.check_run(8)

    def test_run_09_negate_P1_from_run_1(self):
        self.check_run(9)

    def test_run_10_negate_P0_from_run_1(self):
        self.check_run(10)

    def test_run_11_negate_P3_from_run_7(self):
        self.check_run(11)

    def test_run_12_negate_N_from_run_11(self):
        self.check_run(12)

    def test_run_13_negate_P9_from_run_11(self):
        self.check_run(13)

    def test_run_14_negate_X_from_run_11(self):
        self.check_run(14)

    def test_run_15_negate_P5_from_run_11(self):
        self.check_run(15)

    def test_run_16_negate_P4_from_run_11(self):
        self.check_run(16)

    def test_run_17_negate_N_from_run_14(self):
        self.check_run(17)

    def test_run_18_negate_P9_from_run_14(self):
        self.check_run(18)

    def test_run_19_negate_P8b_from_run_14(self):
        self.check_run(19)

    def test_run_20_negate_P8_from_run_14(self):
        self.check_run(20)

    def test_run_21_negate_P7_from_run_14(self):
        self.check_run(21)

    def test_negating_X_from_the_seed_has_no_solution(self):
        # every expiry date that makes X true makes P6c true before it
        for expiry in ["2028-06-30", "soon", " "]:
            path = trace(make_item(expiry_date=expiry, **ONGOING))
            self.assertEqual(path[-1], ("P6c", True))

    def test_twenty_one_runs_reach_twenty_one_paths(self):
        self.assertEqual(len({tuple(path_of(n)) for n in RUNS}), 21)


if __name__ == "__main__":
    unittest.main()
