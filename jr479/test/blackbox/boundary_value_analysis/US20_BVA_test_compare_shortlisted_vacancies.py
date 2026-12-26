"""US20 black-box boundary value analysis.
Test structure adapted from the shared rs865 boundary value tests.
"""
import unittest
from copy import deepcopy

from jobfinder.applications import compare_shortlisted_vacancies


def make_vacancy(i):
    return {"id": "V" + str(i), "title": "Role " + str(i),
            "status": "published", "arrangement": "remote",
            "pay_min": 30000, "pay_max": 40000, "pay_unit": "year",
            "essential_skills": ["Python"], "essential_qualifications": [],
            "deadline": "2027-01-15"}


class TestCompareShortlistBoundaryValueAnalysis(unittest.TestCase):

    def setUp(self):
        self.vacancies = [make_vacancy(i) for i in range(1, 7)]
        self.shortlist = [{"vacancy_id": v["id"], "archived": False,
                           "saved": deepcopy(v)} for v in self.vacancies]

    def compare(self, count=2):
        # Same valid data for all sizes so only the selection count changes.
        selected = ["V" + str(i) for i in range(1, count + 1)]
        return compare_shortlisted_vacancies(
            selected, self.shortlist, self.vacancies, False)

    def assert_count(self, count):
        message, rows = self.compare(count)
        self.assertEqual(message, f"Comparing {count} vacancies")
        self.assertEqual([row["id"] for row in rows],
                         ["V" + str(i) for i in range(1, count + 1)])

    # The selection range is inclusive: two to four.
    def test_BVA01_empty_selection(self):
        self.assertEqual(self.compare(0),
                         ("Error: choose at least two vacancies to compare", []))

    def test_BVA02_below_minimum(self):
        self.assertEqual(self.compare(1),
                         ("Error: choose at least two vacancies to compare", []))

    def test_BVA03_at_minimum(self):
        self.assert_count(2)

    def test_BVA04_nominal(self):
        self.assert_count(3)

    def test_BVA05_at_maximum(self):
        self.assert_count(4)

    def test_BVA06_above_maximum(self):
        self.assertEqual(self.compare(5),
                         ("Error: no more than four vacancies can be compared", []))

    # Zero requirements changes the displayed text.
    def test_BVA07_zero_requirements(self):
        self.vacancies[0]["essential_skills"] = []
        self.assertEqual(self.compare()[1][0]["requirements"], "none listed")

    def test_BVA08_one_requirement(self):
        self.assertEqual(self.compare()[1][0]["requirements"], "1 essential")

    # Zero pay means unknown; 1 is the smallest positive integer.
    def test_BVA09_zero_pay(self):
        self.vacancies[0].update(pay_min=0, pay_max=0)
        self.assertEqual(self.compare()[1][0]["pay"], "cannot be compared")

    def test_BVA10_one_pound_pay(self):
        self.vacancies[0].update(pay_min=1, pay_max=1)
        self.assertEqual(self.compare()[1][0]["pay"], "£1 to £1 a year")


if __name__ == "__main__":
    unittest.main()
