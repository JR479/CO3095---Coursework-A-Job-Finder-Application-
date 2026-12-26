"""US20 condition testing.
Uses the shared rs865 unittest test structure. Exercise both outcomes of
the comparison decisions, including the archived AND condition.
"""
import unittest
from copy import deepcopy

from jobfinder.applications import compare_shortlisted_vacancies


class TestCompareShortlistConditionTesting(unittest.TestCase):

    def setUp(self):
        self.vacancies = [
            {"id": f"V{i}", "title": f"Role {i}", "status": "published",
             "arrangement": "remote", "pay_min": 30000, "pay_max": 40000,
             "pay_unit": "year", "essential_skills": ["Python"],
             "essential_qualifications": [], "deadline": "2027-01-15"}
            for i in range(1, 6)
        ]
        self.shortlist = [{"vacancy_id": v["id"], "archived": False,
                           "saved": deepcopy(v)} for v in self.vacancies]

    def compare(self, ids=None, include_archived=False):
        ids = ["V1", "V2"] if ids is None else ids
        before = deepcopy((self.shortlist, self.vacancies))
        result = compare_shortlisted_vacancies(
            ids, self.shortlist, self.vacancies, include_archived)
        self.assertEqual((self.shortlist, self.vacancies), before)
        return result

    def row(self, **changes):
        self.vacancies[0].update(changes)
        message, rows = self.compare()
        self.assertEqual(message, "Comparing 2 vacancies")
        return rows[0]

    def test_CT01_valid_selection(self):
        self.assertEqual(self.compare()[1][0],
                         {"id": "V1", "title": "Role 1", "arrangement": "remote",
                          "status": "open", "pay": "£30,000 to £40,000 a year",
                          "requirements": "1 essential", "deadline": "2027-01-15"})

    # Selection checks: make each guard true once.
    def test_CT02_fewer_than_two(self):
        self.assertEqual(self.compare(["V1"]),
                         ("Error: choose at least two vacancies to compare", []))

    def test_CT03_more_than_four(self):
        self.assertEqual(self.compare(["V1", "V2", "V3", "V4", "V5"]),
                         ("Error: no more than four vacancies can be compared", []))

    def test_CT04_duplicate_id(self):
        self.assertEqual(self.compare(["V1", "V1"]),
                         ("Error: V1 was chosen twice", []))

    def test_CT05_entry_missing(self):
        self.shortlist.pop(0)
        self.assertEqual(self.compare(), ("Error: V1 is not on your shortlist", []))

    # When archived is True, include_archived must be evaluated both ways.
    def test_CT06_archived_not_included(self):
        self.shortlist[0]["archived"] = True
        self.assertEqual(self.compare(),
                         ("Error: V1 is archived. Choose to include archived "
                          "entries to compare it", []))

    def test_CT07_archived_included(self):
        self.shortlist[0]["archived"] = True
        message, rows = self.compare(include_archived=True)
        self.assertEqual(message, "Comparing 2 vacancies")
        self.assertEqual(rows[0]["id"], "V1")

    def test_CT08_removed_listing(self):
        self.vacancies.pop(0)
        message, rows = self.compare()
        self.assertEqual(message, "Comparing 2 vacancies")
        self.assertEqual(rows[0]["status"], "REMOVED")
        self.assertEqual(rows[0]["title"], "Role 1")

    def test_CT09_live_closed_listing(self):
        self.assertEqual(self.row(status="closed")["status"], "CLOSED")

    def test_CT10_pay_not_comparable(self):
        self.assertEqual(self.row(pay_min=0, pay_max=0)["pay"], "cannot be compared")

    def test_CT11_no_requirements(self):
        self.assertEqual(self.row(essential_skills=[])["requirements"], "none listed")

    def test_CT12_no_deadline(self):
        self.assertEqual(self.row(deadline="")["deadline"], "no deadline given")

    # Conditions in yearly_pay_range, which US20 calls for each row.
    def test_CT13_minimum_missing(self):
        self.assertEqual(self.row(pay_min=0)["pay"], "£40,000 to £40,000 a year")

    def test_CT14_maximum_missing(self):
        self.assertEqual(self.row(pay_max=0)["pay"], "£30,000 to £30,000 a year")

    def test_CT15_monthly_pay(self):
        self.assertEqual(self.row(pay_min=2000, pay_max=2500, pay_unit="month")["pay"],
                         "£24,000 to £30,000 a year")

    def test_CT16_hourly_pay(self):
        self.assertEqual(self.row(pay_min=15, pay_max=20, pay_unit="hour",
                                  weekly_hours=40, paid_weeks=50)["pay"],
                         "£30,000 to £40,000 a year")

    def test_CT17_zero_hourly_factor(self):
        self.assertEqual(self.row(pay_unit="hour", weekly_hours=0)["pay"],
                         "cannot be compared")

    def test_CT18_unknown_pay_unit(self):
        self.assertEqual(self.row(pay_unit="day")["pay"], "cannot be compared")


if __name__ == "__main__":
    unittest.main()
