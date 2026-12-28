"""US10 white-box tests for group_open_vacancies.

Technique: Branch Testing
Tools: unittest and coverage.py with --branch

T and F mean true and false for each check in search.py. Decision 2
checks the date twice. A blank date stops at 2a in test 6. Test 1 uses a
real date after today to reach 2b.

Even when all the adverts are skipped, the loop still starts and
finishes. Test 1 covers both branches of the loop.

Test                          Branches taken
1 draft, future and closed    loop entered, 1T, 1F 2aF 2bT, 2bF 3T, loop left
2 blank deadline              3F, 5T, 9F
3 deadline passed             5F, 4T
4 closes today, applied       4F, 6T, 9T
5 soon, new and later         6F 7T, 7F 8T, 8F
6 blank publication date      1F 2aT
Today is 2026-12-14.

Test  Expected result
1     every group is empty (all three vacancies are left out)
2     V4 in "no deadline" with the status "not applied"
3     every group is empty
4     V6 in "closing today" with the status "applied"
5     V7 in "closing soon", V8 in "new" and V9 in "later"
6     every group is empty

Actual results: 6/6 passed.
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


def ids_in(group):
    ids = []
    for item in group:
        ids.append(item["id"])
    return ids


class TestGroupOpenVacanciesBranch(unittest.TestCase):

    def test_1_draft_future_and_closed(self):
        vacancies = [
            make_vacancy("V1", "draft", "2026-12-01", "2026-12-31"),
            make_vacancy("V2", "published", "2026-12-15", "2026-12-31"),
            make_vacancy("V3", "closed", "2026-12-01", "2026-12-31")]
        self.assertEqual(EMPTY, group_open_vacancies(vacancies, [], TODAY))

    def test_2_blank_deadline(self):
        vacancies = [make_vacancy("V4", "published", "2026-12-01", "")]
        groups = group_open_vacancies(vacancies, [], TODAY)
        self.assertEqual(["V4"], ids_in(groups["no deadline"]))
        self.assertEqual("not applied", groups["no deadline"][0]["status"])

    def test_3_deadline_passed(self):
        vacancies = [make_vacancy("V5", "published", "2026-12-01",
                                  "2026-12-11")]
        self.assertEqual(EMPTY, group_open_vacancies(vacancies, [], TODAY))

    def test_4_closes_today_and_applied(self):
        vacancies = [make_vacancy("V6", "published", "2026-12-01",
                                  "2026-12-14")]
        groups = group_open_vacancies(vacancies, ["V6"], TODAY)
        self.assertEqual(["V6"], ids_in(groups["closing today"]))
        self.assertEqual("applied", groups["closing today"][0]["status"])

    def test_5_soon_new_and_later(self):
        vacancies = [
            make_vacancy("V7", "published", "2026-12-01", "2026-12-16"),
            make_vacancy("V8", "published", "2026-12-13", "2027-02-01"),
            make_vacancy("V9", "published", "2026-12-01", "2027-02-01")]
        groups = group_open_vacancies(vacancies, [], TODAY)
        self.assertEqual(["V7"], ids_in(groups["closing soon"]))
        self.assertEqual(["V8"], ids_in(groups["new"]))
        self.assertEqual(["V9"], ids_in(groups["later"]))

    def test_6_blank_publication_date(self):
        vacancies = [make_vacancy("V10", "published", "", "2026-12-31")]
        self.assertEqual(EMPTY, group_open_vacancies(vacancies, [], TODAY))


if __name__ == "__main__":
    unittest.main()
