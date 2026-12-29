"""US10 white-box tests for group_open_vacancies.

Technique: Loop Testing
Tools: unittest and coverage.py for the coverage report

A draft still counts as one pass. The loop has to read its status before
it can skip it.
  - skip the loop entirely        (empty list)
  - one pass through the loop     (1 vacancy)
  - two passes through the loop   (2 vacancies)
  - m passes through the loop     (6 vacancies)
There is no limit n on the list length, so the n-1, n and n+1 cases do
not apply. In the six-job test, V3 comes just after a draft and V6 just
after an expired advert. Finding both shows that the loop carried on each
time.
Today is 2026-12-14.

Expected results: 0, 1 and 2 vacancies are shown in the first three
tests. In the six-vacancy test 4 are shown, because the draft and the
vacancy with a passed deadline are left out.

Actual results: 4/4 passed.
"""
import unittest

from jobfinder.search import group_open_vacancies

TODAY = "2026-12-14"


def make_vacancy(number, deadline, status="published"):
    """A vacancy that was advertised a month ago."""
    return {"id": "V" + str(number), "title": "Job " + str(number),
            "status": status, "publish_date": "2026-11-14",
            "deadline": deadline}


def count_shown(groups):
    total = 0
    for name in groups:
        total = total + len(groups[name])
    return total


class TestGroupOpenVacanciesLoop(unittest.TestCase):

    def test_skip_the_loop(self):
        groups = group_open_vacancies([], ["V1"], TODAY)
        self.assertEqual(0, count_shown(groups))
        names = []
        for name in groups:
            names.append(name)
        self.assertEqual(["closing today", "closing soon", "new", "later",
                          "no deadline"], names)

    def test_one_pass(self):
        groups = group_open_vacancies([make_vacancy(1, "2026-12-14")], [],
                                      TODAY)
        self.assertEqual(1, count_shown(groups))
        self.assertEqual("V1", groups["closing today"][0]["id"])

    def test_two_passes(self):
        vacancies = [make_vacancy(1, "2026-12-14"),
                     make_vacancy(2, "2026-12-16")]
        groups = group_open_vacancies(vacancies, ["V2"], TODAY)
        self.assertEqual(2, count_shown(groups))
        self.assertEqual("V1", groups["closing today"][0]["id"])
        self.assertEqual("not applied", groups["closing today"][0]["status"])
        self.assertEqual("V2", groups["closing soon"][0]["id"])
        self.assertEqual("applied", groups["closing soon"][0]["status"])

    def test_six_passes(self):
        # V2 is a draft and V5 has closed. Neither should stop the loop.
        vacancies = [make_vacancy(1, "2026-12-16"),
                     make_vacancy(2, "2026-12-31", "draft"),
                     make_vacancy(3, "2027-01-20"),
                     make_vacancy(4, ""),
                     make_vacancy(5, "2026-12-01"),
                     make_vacancy(6, "2026-12-21")]
        groups = group_open_vacancies(vacancies, [], TODAY)
        self.assertEqual(4, count_shown(groups))
        # The remaining vacancies keep their original order.
        self.assertEqual("V1", groups["closing soon"][0]["id"])
        self.assertEqual("V6", groups["closing soon"][1]["id"])
        self.assertEqual("V3", groups["later"][0]["id"])
        self.assertEqual("V4", groups["no deadline"][0]["id"])


if __name__ == "__main__":
    unittest.main()
