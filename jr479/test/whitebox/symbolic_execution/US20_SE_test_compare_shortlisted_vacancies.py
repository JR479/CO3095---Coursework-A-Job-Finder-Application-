"""US20 symbolic execution (bounded model).
Follows the shared rs865 path-condition approach. Treat the first selected
vacancy as a known valid row and symbolise the second. The count guards
are explored separately; two-row paths are enough to explore the row
decisions. Longer selection and lookup loops are covered by loop testing.

P1 count < 2; P2 count > 4; P3 duplicate; P4 missing entry;
P5 archived and not included; P6 removed; P7 closed (if not removed);
P8 pay unknown; P9 no requirements; P10 no deadline.
Each recorded decision is a (predicate number, Boolean outcome) pair.
"""
import unittest
from collections import namedtuple
from copy import deepcopy
from functools import lru_cache
from itertools import product

from jobfinder.applications import compare_shortlisted_vacancies

Case = namedtuple("Case", "count duplicate member archived include status pay requirements deadline")
SEED = Case(2, False, True, False, False, "open", "year", True, True)

# Concrete pay examples and their expected annual values.
PAY = {
    "year": ({"pay_min": 30000, "pay_max": 40000, "pay_unit": "year"},
             "£30,000 to £40,000 a year"),
    "month": ({"pay_min": 2000, "pay_max": 2500, "pay_unit": "month"},
              "£24,000 to £30,000 a year"),
    "hour": ({"pay_min": 15, "pay_max": 20, "pay_unit": "hour",
              "weekly_hours": 40, "paid_weeks": 50}, "£30,000 to £40,000 a year"),
    "min_only": ({"pay_min": 30000, "pay_max": 0, "pay_unit": "year"},
                 "£30,000 to £30,000 a year"),
    "max_only": ({"pay_min": 0, "pay_max": 40000, "pay_unit": "year"},
                 "£40,000 to £40,000 a year"),
    "unknown": ({"pay_min": 0, "pay_max": 0, "pay_unit": "year"},
                "cannot be compared"),
    "no_hours": ({"pay_min": 15, "pay_max": 20, "pay_unit": "hour",
                  "weekly_hours": 0}, "cannot be compared"),
    "other_unit": ({"pay_min": 100, "pay_max": 200, "pay_unit": "day"},
                   "cannot be compared")
}
UNKNOWN_PAY = {"unknown", "no_hours", "other_unit"}
NORMAL_ROW = tuple((p, False) for p in range(3, 11))
BEFORE_SECOND = ((1, False), (2, False)) + NORMAL_ROW

ERRORS = {
    1: "Error: choose at least two vacancies to compare",
    2: "Error: no more than four vacancies can be compared",
    3: "Error: V1 was chosen twice",
    4: "Error: V2 is not on your shortlist",
    5: "Error: V2 is archived. Choose to include archived entries to compare it"
}


def symbolic_trace(case):
    """Symbolic path under a candidate assignment, in evaluation order."""
    if case.count < 2:
        return ((1, True),)
    if case.count > 4:
        return ((1, False), (2, True))
    path = list(BEFORE_SECOND)
    for number, outcome in [(3, case.duplicate), (4, not case.member),
                            (5, case.archived and not case.include)]:
        path.append((number, outcome))
        if outcome:
            return tuple(path)

    removed = case.status == "removed"
    path.append((6, removed))
    if not removed:
        path.append((7, case.status == "closed"))
    path.extend([(8, case.pay in UNKNOWN_PAY),
                 (9, not case.requirements), (10, not case.deadline)])
    # Any extra selected vacancies are ordinary rows.
    return tuple(path) + NORMAL_ROW * (case.count - 2)


@lru_cache(maxsize=1)
def candidate_paths():
    """Finite representative domain; no production function is used here."""
    domain = product((2, 1, 5, 0, 3, 4), (False, True), (True, False),
                     (False, True), (False, True), ("open", "closed", "removed"),
                     tuple(PAY), (True, False), (True, False))
    return [(case, symbolic_trace(case)) for case in map(Case._make, domain)]


def solve_path(prefix, fixed=None):
    """Find a concrete input satisfying the symbolic path prefix."""
    fixed = fixed or {}
    for case, path in candidate_paths():
        if path[:len(prefix)] != prefix:
            continue
        if all(getattr(case, key) == value for key, value in fixed.items()):
            return case
    return None


def build_case(case):
    """Build input records and independently specified expected output rows."""
    vacancies, shortlist, rows = [], [], {}
    for i in range(1, 6):
        target = i == 2
        status = case.status if target else "open"
        kind = case.pay if target else "year"
        requirements = case.requirements if target else True
        deadline = case.deadline if target else True
        v = {"id": f"V{i}", "title": f"Role {i}",
             "status": "closed" if status == "closed" else "published",
             "arrangement": "remote",
             "essential_skills": ["Python"] if requirements else [],
             "essential_qualifications": [],
             "deadline": "2027-01-15" if deadline else ""}
        changes, expected_pay = PAY[kind]
        v.update(changes)
        if status != "removed":
            vacancies.append(deepcopy(v))
        if not target or case.member:
            shortlist.append({"vacancy_id": v["id"],
                              "archived": case.archived if target else False,
                              "saved": deepcopy(v)})
        rows[v["id"]] = {"id": v["id"], "title": v["title"],
                         "arrangement": "remote",
                         "status": {"open": "open", "closed": "CLOSED",
                                    "removed": "REMOVED"}[status],
                         "pay": expected_pay,
                         "requirements": "1 essential" if requirements else "none listed",
                         "deadline": "2027-01-15" if deadline else "no deadline given"}

    selected = [f"V{i}" for i in range(1, case.count + 1)]
    if case.duplicate and case.count >= 2:
        selected[1] = selected[0]
    return selected, shortlist, vacancies, rows


def expected_result(case, path, selected, rows):
    """An error path returns no rows; a complete valid path returns the selection."""
    last_number, taken = path[-1]
    if last_number in ERRORS and taken:
        return ERRORS[last_number], []
    return f"Comparing {case.count} vacancies", [rows[i] for i in selected]


class TestCompareShortlistSymbolicExecution(unittest.TestCase):

    def run_path(self, path, fixed=None):
        case = solve_path(path, fixed)
        self.assertIsNotNone(case, f"No solution for {path}")
        self.assertEqual(symbolic_trace(case), path)
        ids, shortlist, vacancies, rows = build_case(case)
        before = deepcopy((shortlist, vacancies))
        result = compare_shortlisted_vacancies(ids, shortlist, vacancies, case.include)
        self.assertEqual(result, expected_result(case, path, ids, rows))
        self.assertEqual((shortlist, vacancies), before)

    def test_SE01_L1_too_few(self):
        self.run_path(((1, True),))

    def test_SE02_L2_too_many(self):
        self.run_path(((1, False), (2, True)))

    def test_SE03_L3_duplicate(self):
        self.run_path(BEFORE_SECOND + ((3, True),))

    def test_SE04_L4_missing_entry(self):
        self.run_path(BEFORE_SECOND + ((3, False), (4, True)))

    def test_SE05_L5_archived_excluded(self):
        self.run_path(BEFORE_SECOND + ((3, False), (4, False), (5, True)))

    def test_SE06_all_24_successful_row_paths(self):
        # The three status paths can each combine with both outcomes of P8-P10.
        for status, unknown, none, no_deadline in product(
                ("open", "closed", "removed"), (False, True),
                (False, True), (False, True)):
            row_path = ((3, False), (4, False), (5, False),
                        (6, status == "removed"))
            if status != "removed":
                row_path += ((7, status == "closed"),)
            row_path += ((8, unknown), (9, none), (10, no_deadline))
            with self.subTest(status=status, unknown=unknown,
                              no_requirements=none, no_deadline=no_deadline):
                self.run_path(BEFORE_SECOND + row_path, fixed={"count": 2})

    def test_SE07_refine_pay_helper_paths(self):
        for pay in ("month", "hour", "min_only", "max_only", "no_hours", "other_unit"):
            path = BEFORE_SECOND + ((3, False), (4, False), (5, False),
                                     (6, False), (7, False),
                                     (8, pay in UNKNOWN_PAY), (9, False), (10, False))
            with self.subTest(pay=pay):
                self.run_path(path, fixed={"count": 2, "pay": pay})

    def test_SE08_archived_included(self):
        self.run_path(BEFORE_SECOND + NORMAL_ROW,
                      fixed={"count": 2, "archived": True, "include": True})


if __name__ == "__main__":
    unittest.main()
