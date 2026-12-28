"""US10 white-box tests for group_open_vacancies (research component).

Technique: Symbolic Execution
Tool: unittest checks the examples for the path conditions below.

Symbols
  S = status, P = publish date, D = deadline and I = id of a vacancy
  T = today, A = applied_ids
P0 uses an empty list, so the loop never runs. For the other paths
one vacancy is enough. Each job goes into a group independently.
Each row is a leaf of the tree. Its path condition (PC) collects the
checks that lead there.

Path  Path condition                              Expected result
P0    the list is empty                           no groups filled
P1    S = draft                                   left out
P15   S != draft, P is not a date                 left out
P2    S != draft, P is a date, P > T              left out
P3    S != draft, P is a date, P <= T,
      S != published                              left out
      (P4 to P14 start with S = published, P is a date and P <= T)
P4    D is not a date, I not in A                 no deadline
P5    D is not a date, I in A                     no deadline, applied
P6    D is a date, D < T                          left out
P7    D = T, I not in A                           closing today
P8    D = T, I in A                               closing today, applied
P9    T < D <= T + 7, I not in A                  closing soon
P10   T < D <= T + 7, I in A                      closing soon, applied
P11   D > T + 7, T - P <= 3, I not in A           new
P12   D > T + 7, T - P <= 3, I in A               new, applied
P13   D > T + 7, T - P > 3, I not in A            later
P14   D > T + 7, T - P > 3, I in A                later, applied

The tests use T = 2026-12-14 and I = V1. For P9, V1 must close
between 15 and 21 December inclusive. The applicant hasn't applied
yet, so V1 must be missing from A.

Actual results: 16/16 passed.
"""
import unittest

from jobfinder.search import group_open_vacancies

T = "2026-12-14"


def run_path(status, publish_date, deadline, applied_ids):
    """Return V1's group and application status, or "left out"."""
    vacancy = {"id": "V1", "title": "Data Analyst", "status": status,
               "publish_date": publish_date, "deadline": deadline}
    groups = group_open_vacancies([vacancy], applied_ids, T)
    for name in groups:
        if len(groups[name]) == 1:
            return name + ", " + groups[name][0]["status"]
    return "left out"


class TestGroupOpenVacanciesSymbolic(unittest.TestCase):

    def test_p0_empty_list(self):
        groups = group_open_vacancies([], [], T)
        self.assertEqual({"closing today": [], "closing soon": [], "new": [],
                          "later": [], "no deadline": []}, groups)

    def test_p1_draft(self):
        self.assertEqual("left out",
                         run_path("draft", "2026-12-01", "2026-12-31", []))

    def test_p15_invalid_opening_date(self):
        self.assertEqual("left out",
                         run_path("published", "", "2026-12-31", []))

    def test_p2_published_later(self):
        self.assertEqual("left out",
                         run_path("published", "2026-12-15", "2026-12-31",
                                  []))

    def test_p3_closed(self):
        self.assertEqual("left out",
                         run_path("closed", "2026-12-01", "2026-12-31", []))

    def test_p4_no_usable_deadline(self):
        self.assertEqual("no deadline, not applied",
                         run_path("published", "2026-12-01", "", []))

    def test_p5_no_usable_deadline_applied(self):
        self.assertEqual("no deadline, applied",
                         run_path("published", "2026-12-01", "", ["V1"]))

    def test_p6_deadline_passed(self):
        self.assertEqual("left out",
                         run_path("published", "2026-12-01", "2026-12-13",
                                  []))

    def test_p7_deadline_today(self):
        self.assertEqual("closing today, not applied",
                         run_path("published", "2026-12-01", "2026-12-14",
                                  []))

    def test_p8_deadline_today_applied(self):
        self.assertEqual("closing today, applied",
                         run_path("published", "2026-12-01", "2026-12-14",
                                  ["V1"]))

    def test_p9_deadline_within_a_week(self):
        self.assertEqual("closing soon, not applied",
                         run_path("published", "2026-12-01", "2026-12-15",
                                  []))

    def test_p10_deadline_within_a_week_applied(self):
        self.assertEqual("closing soon, applied",
                         run_path("published", "2026-12-01", "2026-12-15",
                                  ["V1"]))

    def test_p11_new_listing(self):
        self.assertEqual("new, not applied",
                         run_path("published", "2026-12-14", "2026-12-22",
                                  []))

    def test_p12_new_listing_applied(self):
        self.assertEqual("new, applied",
                         run_path("published", "2026-12-14", "2026-12-22",
                                  ["V1"]))

    def test_p13_later(self):
        self.assertEqual("later, not applied",
                         run_path("published", "2026-12-01", "2026-12-22",
                                  []))

    def test_p14_later_applied(self):
        self.assertEqual("later, applied",
                         run_path("published", "2026-12-01", "2026-12-22",
                                  ["V1"]))


if __name__ == "__main__":
    unittest.main()
