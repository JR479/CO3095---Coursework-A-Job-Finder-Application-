"""US10 black-box tests for group_open_vacancies.

Technique: Boundary Value Analysis
Tools: unittest and coverage.py

Today is 2026-12-14. Test 1 uses an old advert so only the deadline
affects its group. A deadline 1 to 7 days away gives "closing soon".
Bring it forward to today and the job moves to "closing today".

Test 2 keeps the deadline well ahead and varies the advert's age.
An advert is "new" for days 0 to 3. Both tests follow the lecture
example by checking each endpoint, a day either side of it and low,
middle and high values.

Test 1: the deadline (published on 2026-11-01, so it is never "new")
Value                          Expected
2026-11-20, 24 days ago (low)  left out
2026-12-13, yesterday          left out
2026-12-14, today              closing today
2026-12-15, tomorrow (a)       closing soon
2026-12-16, in 2 days          closing soon
2026-12-18, in 4 days (middle) closing soon
2026-12-20, in 6 days          closing soon
2026-12-21, in 7 days (b)      closing soon
2026-12-22, in 8 days          later
2027-03-01, in 11 weeks (high) later

Test 2: the advert date (deadline 2027-01-31, so it is never closing
soon)
Value                          Expected
2026-12-28, in 2 weeks (low)   left out
2026-12-15, tomorrow           left out
2026-12-14, today (a)          new
2026-12-13, 1 day ago          new
2026-12-12, 2 days ago         new
2026-12-11, 3 days ago (b)     new
2026-12-10, 4 days ago         later
2026-10-05, 10 weeks ago       later
(high)
Days 1 and 2 already cover the middle of the 0 to 3 day range.

Tests 3 to 5: the smallest inputs
Boundary                       Value tested       Expected
size of the vacancy list       empty list         nothing shown
shortest deadline text         blank              no deadline
size of the applied list       one id             applied

Actual results: 5/5 passed.
"""
import unittest

from jobfinder.search import group_open_vacancies

TODAY = "2026-12-14"


def make_vacancy(publish_date, deadline):
    """Build a published vacancy with the two dates being tested."""
    return {"id": "V1", "title": "Data Analyst", "status": "published",
            "publish_date": publish_date, "deadline": deadline}


def group_of(groups):
    """Return the group containing V1, or "" if V1 is missing."""
    for name in groups:
        if len(groups[name]) == 1:
            return name
    return ""


def group_for(publish_date, deadline):
    """Find the group for a job with these dates."""
    vacancy = make_vacancy(publish_date, deadline)
    return group_of(group_open_vacancies([vacancy], [], TODAY))


class TestGroupOpenVacanciesBVA(unittest.TestCase):

    def test_1_deadline(self):
        published = "2026-11-01"
        self.assertEqual("", group_for(published, "2026-11-20"))
        self.assertEqual("", group_for(published, "2026-12-13"))
        self.assertEqual("closing today", group_for(published, "2026-12-14"))
        self.assertEqual("closing soon", group_for(published, "2026-12-15"))
        self.assertEqual("closing soon", group_for(published, "2026-12-16"))
        self.assertEqual("closing soon", group_for(published, "2026-12-18"))
        self.assertEqual("closing soon", group_for(published, "2026-12-20"))
        self.assertEqual("closing soon", group_for(published, "2026-12-21"))
        self.assertEqual("later", group_for(published, "2026-12-22"))
        self.assertEqual("later", group_for(published, "2027-03-01"))

    def test_2_advert_date(self):
        deadline = "2027-01-31"
        self.assertEqual("", group_for("2026-12-28", deadline))
        self.assertEqual("", group_for("2026-12-15", deadline))
        self.assertEqual("new", group_for("2026-12-14", deadline))
        self.assertEqual("new", group_for("2026-12-13", deadline))
        self.assertEqual("new", group_for("2026-12-12", deadline))
        self.assertEqual("new", group_for("2026-12-11", deadline))
        self.assertEqual("later", group_for("2026-12-10", deadline))
        self.assertEqual("later", group_for("2026-10-05", deadline))

    def test_3_empty_list_gives_five_empty_groups(self):
        groups = group_open_vacancies([], [], TODAY)
        self.assertEqual({"closing today": [], "closing soon": [], "new": [],
                          "later": [], "no deadline": []}, groups)

    def test_4_blank_deadline_has_no_deadline(self):
        self.assertEqual("no deadline", group_for("2026-11-01", ""))

    def test_5_applied_list_with_one_id(self):
        vacancy = make_vacancy("2026-11-01", "2026-12-15")
        groups = group_open_vacancies([vacancy], ["V1"], TODAY)
        self.assertEqual("applied", groups["closing soon"][0]["status"])


if __name__ == "__main__":
    unittest.main()
