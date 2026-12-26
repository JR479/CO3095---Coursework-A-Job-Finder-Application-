"""US20 black-box equivalence partitioning.
Test structure adapted from the shared rs865 equivalence partitioning tests.
"""
import unittest
from copy import deepcopy

from jobfinder.applications import compare_shortlisted_vacancies


def make_vacancy(vacancy_id, **changes):
    vacancy = {"id": vacancy_id, "title": "Role " + vacancy_id,
               "status": "published", "arrangement": "remote",
               "pay_min": 30000, "pay_max": 40000, "pay_unit": "year",
               "essential_skills": ["Python"], "essential_qualifications": [],
               "deadline": "2027-01-15"}
    vacancy.update(changes)
    return vacancy


def make_entry(vacancy, archived=False):
    return {"vacancy_id": vacancy["id"], "archived": archived,
            "priority": 3, "notes": "", "applied": False,
            "saved": deepcopy(vacancy)}


class TestCompareShortlistEquivalencePartitioning(unittest.TestCase):

    def setUp(self):
        self.vacancies = [make_vacancy("V" + str(i)) for i in range(1, 6)]
        self.shortlist = [make_entry(v) for v in self.vacancies]

    def compare(self, selected=None, include_archived=False):
        selected = ["V1", "V2"] if selected is None else selected
        before = deepcopy((self.shortlist, self.vacancies))
        result = compare_shortlisted_vacancies(
            selected, self.shortlist, self.vacancies, include_archived)
        self.assertEqual((self.shortlist, self.vacancies), before)
        return result

    def row(self, **changes):
        # Only change the detail under test; V2 stays as a normal vacancy.
        self.vacancies[0].update(changes)
        message, rows = self.compare()
        self.assertEqual(message, "Comparing 2 vacancies")
        self.assertEqual(len(rows), 2)
        return rows[0]

    # Valid classes
    def test_EP01_valid_pair(self):
        message, rows = self.compare()
        self.assertEqual(message, "Comparing 2 vacancies")
        self.assertEqual(rows, [
            {"id": i, "title": "Role " + i, "arrangement": "remote",
             "status": "open", "pay": "£30,000 to £40,000 a year",
             "requirements": "1 essential", "deadline": "2027-01-15"}
            for i in ["V1", "V2"]
        ])

    def test_EP02_selected_order(self):
        message, rows = self.compare(["V3", "V1", "V2"])
        self.assertEqual(message, "Comparing 3 vacancies")
        self.assertEqual([r["id"] for r in rows], ["V3", "V1", "V2"])

    def test_EP03_archive_included(self):
        self.shortlist[0]["archived"] = True
        message, rows = self.compare(include_archived=True)
        self.assertEqual(message, "Comparing 2 vacancies")
        self.assertEqual(rows[0]["id"], "V1")

    def test_EP04_removed_listing_uses_saved_copy(self):
        self.shortlist[0]["archived"] = True
        self.shortlist[0]["saved"]["title"] = "Saved role"
        self.vacancies.pop(0)
        message, rows = self.compare(include_archived=True)
        self.assertEqual(message, "Comparing 2 vacancies")
        self.assertEqual(rows[0]["title"], "Saved role")
        self.assertEqual(rows[0]["status"], "REMOVED")

    def test_EP05_live_details_take_precedence(self):
        row = self.row(title="Updated role", arrangement="hybrid")
        self.assertEqual(row["title"], "Updated role")
        self.assertEqual(row["arrangement"], "hybrid")

    def test_EP06_closed_status(self):
        self.assertEqual(self.row(status="closed")["status"], "CLOSED")

    def test_EP07_monthly_pay(self):
        row = self.row(pay_min=2200, pay_max=2400, pay_unit="month")
        self.assertEqual(row["pay"], "£26,400 to £28,800 a year")

    def test_EP08_hourly_pay(self):
        row = self.row(pay_min=15, pay_max=18, pay_unit="hour",
                       weekly_hours=40, paid_weeks=50)
        self.assertEqual(row["pay"], "£30,000 to £36,000 a year")

    def test_EP09_pay_not_given(self):
        self.assertEqual(self.row(pay_min=0, pay_max=0)["pay"],
                         "cannot be compared")

    def test_EP10_unknown_pay_unit(self):
        self.assertEqual(self.row(pay_unit="day")["pay"],
                         "cannot be compared")

    def test_EP11_hourly_missing_hours(self):
        self.assertEqual(self.row(pay_unit="hour")["pay"],
                         "cannot be compared")

    def test_EP12_minimum_pay_only(self):
        self.assertEqual(self.row(pay_max=0)["pay"],
                         "£30,000 to £30,000 a year")

    def test_EP13_maximum_pay_only(self):
        self.assertEqual(self.row(pay_min=0)["pay"],
                         "£40,000 to £40,000 a year")

    def test_EP14_no_requirements(self):
        row = self.row(essential_skills=[], essential_qualifications=[])
        self.assertEqual(row["requirements"], "none listed")

    def test_EP15_skills_and_qualifications_combined(self):
        row = self.row(essential_skills=["Python", "SQL"],
                       essential_qualifications=["Degree"])
        self.assertEqual(row["requirements"], "3 essential")

    def test_EP16_no_deadline(self):
        self.assertEqual(self.row(deadline="")["deadline"], "no deadline given")

    # Invalid classes. A rejected comparison must not return partial rows.
    def test_EP17_too_few(self):
        self.assertEqual(self.compare(["V1"]),
                         ("Error: choose at least two vacancies to compare", []))

    def test_EP18_too_many(self):
        self.assertEqual(self.compare(["V1", "V2", "V3", "V4", "V5"]),
                         ("Error: no more than four vacancies can be compared", []))

    def test_EP19_duplicate(self):
        self.assertEqual(self.compare(["V1", "V2", "V1"]),
                         ("Error: V1 was chosen twice", []))

    def test_EP20_not_shortlisted(self):
        self.shortlist.pop(1)
        self.assertEqual(self.compare(),
                         ("Error: V2 is not on your shortlist", []))

    def test_EP21_archived_excluded(self):
        self.shortlist[1]["archived"] = True
        self.assertEqual(self.compare(),
                         ("Error: V2 is archived. Choose to include archived "
                          "entries to compare it", []))


if __name__ == "__main__":
    unittest.main()
