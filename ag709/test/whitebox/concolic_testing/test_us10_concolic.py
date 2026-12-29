"""US10 white-box tests for group_open_vacancies (research component).

Technique: Concolic Testing
Tool: unittest runs one test per row. See __init__.py for the method.

S is the status, P the publication date, D the deadline and I the
vacancy ID. T is today and A holds the IDs already applied for.
Run 2 adds V1 to A. Its status changes to "applied" but it stays
in "later". Run 3 moves the posting date forward, putting V1 in
"new". P5, P8, P10 and P12 in test_us10_symbolic.py cover jobs the
user has applied for in the other groups.

"..." stands for the checks this run shares with run 1.

Run  Input (T = 2026-12-14)      Path condition seen         Negated next
1    vacancy V1, published,      list not empty,             I not in A
     P = 2026-12-01,             S != draft, P is a date,
     D = 2027-01-31, A = []      P <= T, S = published,
                                 D is a date,
                                 D >= T, D != T, D - T > 7,
                                 T - P > 3, I not in A
2    run 1 with A = [V1]         ..., I in A                 T - P > 3
3    run 1 with P = 2026-12-12   ..., T - P <= 3             D - T > 7
4    run 1 with D = 2026-12-17   ..., D - T <= 7             D != T
5    run 1 with D = 2026-12-14   ..., D = T                  D >= T
6    run 1 with D = 2026-12-13   ..., D < T                  D is a date
7    run 1 with D = ""           ..., D is not a date        S = published
8    run 1 with S = closed       ..., P <= T, S != published P <= T
9    run 1 with P = 2026-12-15   ..., P is a date, P > T     P is a date
10   run 1 with P = ""           ..., P is not a date        S != draft
11   run 1 with S = draft        ..., S = draft              list not empty
12   empty list                  the loop is not entered     (nothing left)

Expected results by run
  runs 1 and 2          V1 in "later" (with the status "applied" in
                        run 2)
  run 3                 V1 in "new"
  run 4                 V1 in "closing soon"
  run 5                 V1 in "closing today"
  run 7                 V1 in "no deadline"
  run 6 and runs 8 to 12   nothing is shown

Actual results: 12/12 passed.
"""
import unittest

from jobfinder.search import group_open_vacancies

T = "2026-12-14"
EMPTY = {"closing today": [], "closing soon": [], "new": [], "later": [],
         "no deadline": []}


def run(status, publish_date, deadline, applied_ids):
    """Group V1 on its own."""
    vacancy = {"id": "V1", "title": "Data Analyst", "status": status,
               "publish_date": publish_date, "deadline": deadline}
    return group_open_vacancies([vacancy], applied_ids, T)


def item(deadline, status):
    return [{"id": "V1", "title": "Data Analyst", "deadline": deadline,
             "status": status}]


class TestGroupOpenVacanciesConcolic(unittest.TestCase):

    def test_run_1_first_input(self):
        groups = run("published", "2026-12-01", "2027-01-31", [])
        self.assertEqual(item("2027-01-31", "not applied"), groups["later"])

    def test_run_2_applied(self):
        groups = run("published", "2026-12-01", "2027-01-31", ["V1"])
        self.assertEqual(item("2027-01-31", "applied"), groups["later"])

    def test_run_3_advertised_two_days_ago(self):
        groups = run("published", "2026-12-12", "2027-01-31", [])
        self.assertEqual(item("2027-01-31", "not applied"), groups["new"])

    def test_run_4_deadline_in_three_days(self):
        groups = run("published", "2026-12-01", "2026-12-17", [])
        self.assertEqual(item("2026-12-17", "not applied"),
                         groups["closing soon"])

    def test_run_5_deadline_today(self):
        groups = run("published", "2026-12-01", "2026-12-14", [])
        self.assertEqual(item("2026-12-14", "not applied"),
                         groups["closing today"])

    def test_run_6_deadline_yesterday(self):
        self.assertEqual(EMPTY,
                         run("published", "2026-12-01", "2026-12-13", []))

    def test_run_7_no_deadline(self):
        groups = run("published", "2026-12-01", "", [])
        self.assertEqual(item("", "not applied"), groups["no deadline"])

    def test_run_8_closed(self):
        self.assertEqual(EMPTY,
                         run("closed", "2026-12-01", "2027-01-31", []))

    def test_run_9_published_tomorrow(self):
        self.assertEqual(EMPTY,
                         run("published", "2026-12-15", "2027-01-31", []))

    def test_run_10_blank_publication_date(self):
        self.assertEqual(EMPTY, run("published", "", "2027-01-31", []))

    def test_run_11_draft(self):
        self.assertEqual(EMPTY, run("draft", "2026-12-01", "2027-01-31", []))

    def test_run_12_empty_list(self):
        self.assertEqual(EMPTY, group_open_vacancies([], [], T))


if __name__ == "__main__":
    unittest.main()
