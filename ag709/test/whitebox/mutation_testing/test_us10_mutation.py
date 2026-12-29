"""US10 white-box tests for group_open_vacancies.

Technique: Mutation Testing
Tool: unittest.

The decision numbers refer to jobfinder/search.py.

Mutant  Decision  Operator  Original                Changed to
M1      2         ROR       publish_date > today    publish_date >= today
M2      4         ROR       deadline < today        deadline <= today
M3      7         ROR       <= CLOSING_SOON_DAYS    < CLOSING_SOON_DAYS
M4      7         SVR       CLOSING_SOON_DAYS       NEW_LISTING_DAYS
M5      8         ROR       <= NEW_LISTING_DAYS     < NEW_LISTING_DAYS
M6      9         UOI       id in applied_ids       not id in applied_ids
M7      6         ROR       deadline == today       deadline <= today
M8      7         ABS       days_between(today,     abs(days_between(today,
                            deadline)               deadline))

K marks a test that fails on the mutant.

        T1   T2   T3   T4   T5
M1      K    -    -    -    -
M2      -    K    -    -    -
M3      -    -    K    -    -
M4      -    -    K    -    -
M5      -    -    -    K    -
M6      K    K    K    K    K
M7      -    -    -    -    -
M8      -    -    -    -    -

M7 is equivalent. Decision 4 already skips jobs that closed before
today. At decision 6, only today's deadline can pass either "=="
or "<=".

M8 is also equivalent. By decision 7 every remaining deadline is
in the future, so abs() leaves the positive day count alone.

Mutation score = killed / (total - equivalent) = 6 / (8 - 2) = 100%

The branch_testing tests reach 100% branch coverage but miss M1,
M3, M4 and M5. The tests below use the exact cut-offs for publishing
and grouping a vacancy to catch those changes.
There is no arithmetic or use of "and" or "or" in this function,
so AOR and COR do not apply.
Today is 2026-12-14.

Expected results on the real code:
T1  V1 (published today) is in "new"
T2  V2 (deadline today) is in "closing today"
T3  V3 (deadline in 7 days) is in "closing soon" and not in "later"
T4  V4 (published 3 days ago) is in "new" and not in "later"
T5  V5 is in "later" with the status "applied"

Actual results: 5/5 passed.
"""
import unittest

from jobfinder.search import group_open_vacancies

TODAY = "2026-12-14"


def make_vacancy(vacancy_id, publish_date, deadline):
    return {"id": vacancy_id, "title": "Job " + vacancy_id,
            "status": "published", "publish_date": publish_date,
            "deadline": deadline}


def item(vacancy_id, deadline, status):
    return {"id": vacancy_id, "title": "Job " + vacancy_id,
            "deadline": deadline, "status": status}


class TestGroupOpenVacanciesMutation(unittest.TestCase):

    def test_1_published_today(self):
        # M1 skips jobs posted today.
        vacancies = [make_vacancy("V1", "2026-12-14", "2027-01-31")]
        groups = group_open_vacancies(vacancies, [], TODAY)
        self.assertEqual([item("V1", "2027-01-31", "not applied")],
                         groups["new"])

    def test_2_deadline_is_today(self):
        # M2 shuts applications a day early.
        vacancies = [make_vacancy("V2", "2026-11-02", "2026-12-14")]
        groups = group_open_vacancies(vacancies, [], TODAY)
        self.assertEqual([item("V2", "2026-12-14", "not applied")],
                         groups["closing today"])

    def test_3_deadline_in_seven_days(self):
        # 7 days is still "closing soon". M3 and M4 move it to "later"
        vacancies = [make_vacancy("V3", "2026-11-02", "2026-12-21")]
        groups = group_open_vacancies(vacancies, [], TODAY)
        self.assertEqual([item("V3", "2026-12-21", "not applied")],
                         groups["closing soon"])
        self.assertEqual([], groups["later"])

    def test_4_published_three_days_ago(self):
        # 3 days old is still "new". M5 moves it to "later"
        vacancies = [make_vacancy("V4", "2026-12-11", "2027-01-31")]
        groups = group_open_vacancies(vacancies, [], TODAY)
        self.assertEqual([item("V4", "2027-01-31", "not applied")],
                         groups["new"])
        self.assertEqual([], groups["later"])

    def test_5_applied_vacancy(self):
        # M6 swaps "applied" and "not applied"
        vacancies = [make_vacancy("V5", "2026-11-02", "2027-01-31")]
        groups = group_open_vacancies(vacancies, ["V5"], TODAY)
        self.assertEqual([item("V5", "2027-01-31", "applied")],
                         groups["later"])


if __name__ == "__main__":
    unittest.main()
