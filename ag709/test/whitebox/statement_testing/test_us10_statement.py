"""US10 white-box tests for group_open_vacancies.

Technique: Statement Testing
Tools: unittest and coverage.py for statement coverage

V7 closes on 18 December. It stays in "closing soon" in tests 2 and 3,
even when test 3 marks it as "applied".
  test 1  the five "continue" statements (decision 2 skips both
          invalid publication dates and future publication dates)
  test 2  the five statements that choose a group, the "not applied"
          statement and the append
  test 3  the "applied" statement
Today is 2026-12-14.

Expected results:
  test 1  all five vacancies are left out, so every group is empty
  test 2  V5 to V9 are shown, one in each group (no deadline, closing
          today, closing soon, new and later)
  test 3  V7 is shown with the status "applied"

Actual results: 3/3 passed.
"""
import unittest

from jobfinder.search import group_open_vacancies

TODAY = "2026-12-14"


def make_vacancy(vacancy_id, status, publish_date, deadline):
    return {"id": vacancy_id, "title": "Job " + vacancy_id,
            "status": status, "publish_date": publish_date,
            "deadline": deadline}


class TestGroupOpenVacanciesStatement(unittest.TestCase):

    def test_vacancies_that_are_left_out(self):
        vacancies = [make_vacancy("V1", "draft", "2026-12-01", "2026-12-31"),
                     make_vacancy("V2", "published", "2026-12-20",
                                  "2027-01-20"),
                     make_vacancy("V3", "closed", "2026-12-01",
                                  "2026-12-31"),
                     make_vacancy("V4", "published", "2026-11-01",
                                  "2026-12-10"),
                     make_vacancy("V10", "published", "", "2027-01-31")]
        expected = {"closing today": [], "closing soon": [], "new": [],
                    "later": [], "no deadline": []}
        self.assertEqual(expected,
                         group_open_vacancies(vacancies, [], TODAY))

    def test_one_vacancy_for_each_group(self):
        vacancies = [make_vacancy("V5", "published", "2026-10-01", ""),
                     make_vacancy("V6", "published", "2026-11-20",
                                  "2026-12-14"),
                     make_vacancy("V7", "published", "2026-12-01",
                                  "2026-12-18"),
                     make_vacancy("V8", "published", "2026-12-12",
                                  "2027-01-15"),
                     make_vacancy("V9", "published", "2026-11-01",
                                  "2027-01-31")]
        groups = group_open_vacancies(vacancies, [], TODAY)
        self.assertEqual([{"id": "V5", "title": "Job V5", "deadline": "",
                           "status": "not applied"}], groups["no deadline"])
        self.assertEqual("V6", groups["closing today"][0]["id"])
        self.assertEqual("V7", groups["closing soon"][0]["id"])
        self.assertEqual("V8", groups["new"][0]["id"])
        self.assertEqual("V9", groups["later"][0]["id"])

    def test_vacancy_already_applied_for(self):
        vacancies = [make_vacancy("V7", "published", "2026-12-01",
                                  "2026-12-18")]
        groups = group_open_vacancies(vacancies, ["V7"], TODAY)
        self.assertEqual("applied", groups["closing soon"][0]["status"])


if __name__ == "__main__":
    unittest.main()
