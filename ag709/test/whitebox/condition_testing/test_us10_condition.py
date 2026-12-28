"""US10 white-box tests for group_open_vacancies.

Technique: Condition Testing
Tools: unittest and coverage.py for the coverage report

Each check has one condition. Test 2 uses two adverts. V4 has no
deadline, so C5 puts it in "no deadline" straight away. V5 has a date, so
C4 checks whether it has passed.

  C1  vacancy["status"] == "draft"
  C2a to_date(vacancy.get("publish_date")) is None
  C2b vacancy["publish_date"] > today
  C3  vacancy["status"] != "published"
  C5  to_date(deadline) is None
  C4  deadline < today
  C6  deadline == today
  C7  days_between(today, deadline) <= CLOSING_SOON_DAYS
  C8  days_between(vacancy["publish_date"], today) <= NEW_LISTING_DAYS
  C9  vacancy["id"] in applied_ids

Test                     Conditions made true     Conditions made false
1 left out early         C1, C2b, C3              C1, C2a, C2b
2 deadline checks        C5, C4                   C1, C2a, C2b, C3, C5, C9
3 urgent and applied     C6, C7, C8, C9           C1 to C7
4 nothing is true        (none)                   C1 to C9
5 invalid opening date   C2a                      C1
Today is 2026-12-14.

Test  Expected result
1     all three vacancies are left out
2     V4 in "no deadline", V5 left out
3     V6 in "closing today", V7 in "closing soon" and V8 in "new",
      all with the status "applied"
4     V9 in "later" with the status "not applied"
5     V10 left out before comparing its publication date with today

Actual results: 5/5 passed.
"""
import unittest

from jobfinder.search import group_open_vacancies

TODAY = "2026-12-14"
EMPTY = {"closing today": [], "closing soon": [], "new": [], "later": [],
         "no deadline": []}


def make_vacancy(vacancy_id, status, publish_date, deadline):
    return {"id": vacancy_id, "title": "Job " + vacancy_id,
            "status": status, "publish_date": publish_date,
            "deadline": deadline}


class TestGroupOpenVacanciesCondition(unittest.TestCase):

    def test_1_conditions_that_leave_a_vacancy_out_early(self):
        vacancies = [
            make_vacancy("V1", "draft", "2026-12-01", "2026-12-31"),
            make_vacancy("V2", "published", "2026-12-25", "2027-01-31"),
            make_vacancy("V3", "closed", "2026-11-01", "2026-12-31")]
        self.assertEqual(EMPTY, group_open_vacancies(vacancies, [], TODAY))

    def test_2_deadline_conditions(self):
        vacancies = [
            make_vacancy("V4", "published", "2026-11-01", "not set"),
            make_vacancy("V5", "published", "2026-11-01", "2026-11-30")]
        groups = group_open_vacancies(vacancies, [], TODAY)
        self.assertEqual([{"id": "V4", "title": "Job V4",
                           "deadline": "not set", "status": "not applied"}],
                         groups["no deadline"])
        # Only V5 reaches C4. V4 has no date to compare.
        self.assertEqual([], groups["closing soon"])

    def test_3_urgency_conditions_and_applied(self):
        vacancies = [
            make_vacancy("V6", "published", "2026-11-01", "2026-12-14"),
            make_vacancy("V7", "published", "2026-11-01", "2026-12-20"),
            make_vacancy("V8", "published", "2026-12-14", "2027-01-31")]
        groups = group_open_vacancies(vacancies, ["V6", "V7", "V8"], TODAY)
        self.assertEqual([{"id": "V6", "title": "Job V6",
                           "deadline": "2026-12-14", "status": "applied"}],
                         groups["closing today"])
        self.assertEqual([{"id": "V7", "title": "Job V7",
                           "deadline": "2026-12-20", "status": "applied"}],
                         groups["closing soon"])
        self.assertEqual([{"id": "V8", "title": "Job V8",
                           "deadline": "2027-01-31", "status": "applied"}],
                         groups["new"])

    def test_4_every_condition_false(self):
        vacancies = [make_vacancy("V9", "published", "2026-11-01",
                                  "2027-01-31")]
        groups = group_open_vacancies(vacancies, ["V1"], TODAY)
        self.assertEqual([{"id": "V9", "title": "Job V9",
                           "deadline": "2027-01-31",
                           "status": "not applied"}], groups["later"])

    def test_5_invalid_publication_date(self):
        vacancies = [make_vacancy("V10", "published", "2026-11-31", TODAY)]
        self.assertEqual(EMPTY, group_open_vacancies(vacancies, [], TODAY))


if __name__ == "__main__":
    unittest.main()
