"""WHITE-BOX TEST: SYMBOLIC EXECUTION for US07 save_qualification.

Technique: symbolic execution (research component).
The function is run on SYMBOLS instead of real values:
    i = id, Q = the qualifications on the profile, t = title, k = type,
    s = start date, a = award date, r = result, x = expiry date,
    c = is it completed, d = today.
At every `if` the run splits in two, and each branch adds a condition to
the PATH CONDITION (PC). Solving a PC gives real inputs for that path. A
PC with no solution is an INFEASIBLE path.

The decisions (predicates), in order:
    P0  i != "" and i is not in Q     P6c not c and x != ""
    P1  t is blank                    X   x != ""
    P2  s is not a real date          P7  X and k cannot expire
    C   c is true                     P8  X and x is not a real date
    P3  c and a is not a real date    P8b X and x < a
    P4  c and a < s                   P9  one in Q has the same t and a
    P5  c and a > d                   N   i == "" (in _store_item)
    P6a not c and r != ""
    P6b not c and a != ""
P3 to P6c all depend on C, and P7 to P8b all depend on X, so the tree is
drawn with C and X as single splits.

SYMBOLIC TREE (T = true, F = false):

    P0 -T-> L0    P1 -T-> L1    P2 -T-> L2     (each F goes on)
     |
    C --T--> P3 -T-> L3   P4 -T-> L4   P5 -T-> L5
     |        |
     |       X --T--> P7 -T-> L7   P8 -T-> L8   P8b -T-> L8b
     |        |        |
     |        |       END E (completed, with an expiry date)
     |        F
     |       END C (completed, no expiry date)
     F
    P6a -T-> L6a   P6b -T-> L6b   P6c -T-> L6c
     |
    END O (ongoing)

    END E, END C and END O are the same three leaves each time:
        P9 -T-> L9 duplicate   N -T-> L10 added   N -F-> L11 updated

PATH CONDITIONS AND SOLVED VALUES. A = not P0, not P1, not P2.
    PC0   = P0                             i = "U1-Q9"
    PC1   = not P0 and P1                  t = ""
    PC2   = not P0, not P1 and P2          s = "2025-02-30"
    PC3   = A, C and P3                    a = ""
    PC4   = A, C, not P3 and P4            s = 2025-01-06, a = 2024-06-30
    PC5   = A, C, not P3, not P4 and P5    a = "2027-06-30"
    PC7   = A, C, not P3 to P5, X and P7   k = "degree", x = 2028-06-30
    PC8   = ... X, not P7 and P8           x = "soon"
    PC8b  = ... X, not P7, not P8 and P8b  a = 2025-06-30, x = 2025-03-01
    PC6a  = A, not C and P6a               r = "Pass"
    PC6b  = A, not C, not P6a and P6b      r = "", a = 2025-06-30
    PC6c  = A, not C, not P6a, P6b and P6c r = "", a = "", x = 2028-06-30
    END E = A, C, not P3 to P5, X, not P7 to P8b    x = 2028-06-30
    END C = A, C, not P3 to P5, not X               x = ""
    END O = A, not C, not P6a to P6c                r = a = x = ""
    PC9   = END and P9                     t and a of one in Q
    PC10  = END, not P9 and N              i = ""
    PC11  = END, not P9 and not N          i = "U1-Q1"

21 paths: 12 errors and 3 leaves for each of the 3 ends.
INFEASIBLE:
    X on the ongoing route: not P6c says x == "", and X says x != "".
    So P7, P8 and P8b are never true for an ongoing course.

Each test checks that the solved inputs follow the planned path, then
runs the function on them."""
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


LATER = {"expiry_date": "2028-06-30"}
COURSE = dict(ONGOING, title="Data Science")      # the same as U1-Q2

# leaf: (changes to a valid new certificate, expected message)
PATHS = {
    "L0": ({"id": "U1-Q9"}, NO_ITEM),
    "L1": ({"title": ""}, NO_TITLE),
    "L2": ({"start_date": "2025-02-30"}, BAD_START),
    "L3": ({"award_date": ""}, NO_AWARD),
    "L4": ({"award_date": "2024-06-30"}, AWARD_FIRST),
    "L5": ({"award_date": "2027-06-30"}, FUTURE_AWARD),
    "L7": (dict(LATER, type="degree"), NO_EXPIRY),
    "L8": ({"expiry_date": "soon"}, BAD_EXPIRY),
    "L8b": ({"expiry_date": "2025-03-01"}, EXPIRY_FIRST),
    "L6a": (dict(ONGOING, result="Pass"), STILL_ONGOING),
    "L6b": (dict(ONGOING, award_date="2025-06-30"), STILL_ONGOING),
    "L6c": (dict(ONGOING, **LATER), STILL_ONGOING),
    "L9E": (dict(COPY, **LATER), DUPLICATE),
    "L10E": (LATER, SAVED),
    "L11E": (dict(LATER, id="U1-Q1"), SAVED),
    "L9C": (COPY, DUPLICATE),
    "L10C": ({}, SAVED),
    "L11C": ({"id": "U1-Q1"}, SAVED),
    "L9O": (COURSE, DUPLICATE),
    "L10O": (ONGOING, SAVED),
    "L11O": (dict(ONGOING, id="U1-Q1"), SAVED),
}


class TestQualificationSymbolicExecution(unittest.TestCase):

    def run_path(self, leaf, true_ones):
        changes, expected = PATHS[leaf]
        # the solved inputs must follow this leaf's path condition
        path = trace(make_item(**changes))
        self.assertEqual([name for name, value in path if value],
                         true_ones, leaf)
        self.assertEqual(save(make_profile(), **changes), expected)

    def test_path_L0_PC0(self):
        self.run_path("L0", ["P0"])

    def test_path_L1_PC1(self):
        self.run_path("L1", ["P1"])

    def test_path_L2_PC2(self):
        self.run_path("L2", ["P2"])

    def test_path_L3_PC3(self):
        self.run_path("L3", ["C", "P3"])

    def test_path_L4_PC4(self):
        self.run_path("L4", ["C", "P4"])

    def test_path_L5_PC5(self):
        self.run_path("L5", ["C", "P5"])

    def test_path_L7_PC7(self):
        self.run_path("L7", ["C", "X", "P7"])

    def test_path_L8_PC8(self):
        self.run_path("L8", ["C", "X", "P8"])

    def test_path_L8b_PC8b(self):
        self.run_path("L8b", ["C", "X", "P8b"])

    def test_path_L6a_PC6a(self):
        self.run_path("L6a", ["P6a"])

    def test_path_L6b_PC6b(self):
        self.run_path("L6b", ["P6b"])

    def test_path_L6c_PC6c(self):
        self.run_path("L6c", ["P6c"])

    def test_path_L9E_PC9E(self):
        self.run_path("L9E", ["C", "X", "P9"])

    def test_path_L10E_PC10E(self):
        self.run_path("L10E", ["C", "X", "N"])

    def test_path_L11E_PC11E(self):
        self.run_path("L11E", ["C", "X"])

    def test_path_L9C_PC9C(self):
        self.run_path("L9C", ["C", "P9"])

    def test_path_L10C_PC10C(self):
        self.run_path("L10C", ["C", "N"])

    def test_path_L11C_PC11C(self):
        self.run_path("L11C", ["C"])

    def test_path_L9O_PC9O(self):
        self.run_path("L9O", ["P9"])

    def test_path_L10O_PC10O(self):
        self.run_path("L10O", ["N"])

    def test_path_L11O_PC11O(self):
        self.run_path("L11O", [])

    def test_twenty_one_different_paths(self):
        self.assertEqual(len({tuple(trace(make_item(**changes)))
                              for changes, _ in PATHS.values()}), 21)

    def test_infeasible_expiry_checks_for_an_ongoing_course(self):
        # any expiry date at all is stopped by P6c first
        for expiry in ["2028-06-30", "soon", "2020-01-01"]:
            for kind in ["certificate", "degree"]:
                self.assertEqual(
                    save(make_profile(), type=kind, expiry_date=expiry,
                         **ONGOING), STILL_ONGOING)


if __name__ == "__main__":
    unittest.main()
