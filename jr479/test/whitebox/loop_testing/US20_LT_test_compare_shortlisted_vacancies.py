"""US20 loop testing.
Follows the shared rs865 loop-testing pattern. Count actual passes of the
selection loop and the two lookup loops without changing production code.
"""
import unittest
from copy import deepcopy

from jobfinder.applications import compare_shortlisted_vacancies


class CountingList(list):

    def __init__(self, values):
        super().__init__(values)
        self.passes = []

    def __iter__(self):
        # Keep a separate count for every call to the iterator.
        self.passes.append(0)
        index = len(self.passes) - 1
        for item in super().__iter__():
            self.passes[index] += 1
            yield item


def make_vacancies(count):
    return [{"id": f"V{i}", "title": f"Role {i}", "status": "published",
             "arrangement": "remote", "pay_min": 30000, "pay_max": 40000,
             "pay_unit": "year", "essential_skills": ["Python"],
             "deadline": "2027-01-15"} for i in range(1, count + 1)]


def make_shortlist(vacancies):
    return [{"vacancy_id": v["id"], "archived": False, "saved": deepcopy(v)}
            for v in vacancies]


class TestCompareShortlistLoopTesting(unittest.TestCase):

    def run_case(self, ids, count=5, entries=None, live=True):
        vacancies = make_vacancies(count)
        shortlist = make_shortlist(vacancies) if entries is None else entries
        selected = CountingList(ids)
        shortlist = CountingList(shortlist)
        vacancies = CountingList(vacancies if live else [])
        result = compare_shortlisted_vacancies(selected, shortlist, vacancies, False)
        return result, selected.passes, shortlist.passes, vacancies.passes

    # Invalid selection lengths return before the comparison loop starts.
    def test_LT01_zero_selected(self):
        result, passes, _, _ = self.run_case([])
        self.assertEqual(result, ("Error: choose at least two vacancies to compare", []))
        self.assertEqual(passes, [])

    def test_LT02_one_selected(self):
        result, passes, _, _ = self.run_case(["V1"])
        self.assertEqual(result, ("Error: choose at least two vacancies to compare", []))
        self.assertEqual(passes, [])

    def test_LT03_two_selected(self):
        result, passes, shortlist, vacancies = self.run_case(["V1", "V2"])
        self.assertEqual(result[0], "Comparing 2 vacancies")
        self.assertEqual(passes, [2])
        self.assertEqual(shortlist, [1, 2])
        # Each row calls find_by_id twice: details, then status.
        self.assertEqual(vacancies, [1, 1, 2, 2])

    def test_LT04_three_selected(self):
        result, passes, _, _ = self.run_case(["V1", "V2", "V3"])
        self.assertEqual(result[0], "Comparing 3 vacancies")
        self.assertEqual(passes, [3])

    def test_LT05_four_selected(self):
        result, passes, _, _ = self.run_case(["V1", "V2", "V3", "V4"])
        self.assertEqual(result[0], "Comparing 4 vacancies")
        self.assertEqual(passes, [4])

    def test_LT06_five_selected(self):
        result, passes, _, _ = self.run_case(["V1", "V2", "V3", "V4", "V5"])
        self.assertEqual(result, ("Error: no more than four vacancies can be compared", []))
        self.assertEqual(passes, [])

    # Early returns must stop further comparisons.
    def test_LT07_duplicate_stops_on_second(self):
        result, passes, shortlist, _ = self.run_case(["V1", "V1", "V3"])
        self.assertEqual(result, ("Error: V1 was chosen twice", []))
        self.assertEqual(passes, [2])
        self.assertEqual(shortlist, [1])

    def test_LT08_missing_entry_stops_on_first(self):
        result, passes, shortlist, vacancies = self.run_case(["V9", "V1"])
        self.assertEqual(result, ("Error: V9 is not on your shortlist", []))
        self.assertEqual(passes, [1])
        self.assertEqual(shortlist, [5])
        self.assertEqual(vacancies, [])

    def test_LT09_missing_entry_on_last_iteration(self):
        result, passes, shortlist, _ = self.run_case(["V1", "V2", "V3", "V9"])
        self.assertEqual(result, ("Error: V9 is not on your shortlist", []))
        self.assertEqual(passes, [4])
        self.assertEqual(shortlist, [1, 2, 3, 5])

    def test_LT10_empty_shortlist(self):
        result, passes, shortlist, _ = self.run_case(["V1", "V2"], entries=[])
        self.assertEqual(result, ("Error: V1 is not on your shortlist", []))
        self.assertEqual(passes, [1])
        self.assertEqual(shortlist, [0])

    def test_LT11_empty_live_vacancies(self):
        result, passes, shortlist, vacancies = self.run_case(["V1", "V2"], live=False)
        self.assertEqual(result[0], "Comparing 2 vacancies")
        self.assertEqual([r["status"] for r in result[1]], ["REMOVED", "REMOVED"])
        self.assertEqual(passes, [2])
        self.assertEqual(shortlist, [1, 2])
        self.assertEqual(vacancies, [0, 0, 0, 0])

    def test_LT12_many_lookup_records_first_and_last(self):
        result, passes, shortlist, vacancies = self.run_case(["V1", "V100"], count=100)
        self.assertEqual([r["id"] for r in result[1]], ["V1", "V100"])
        self.assertEqual(passes, [2])
        self.assertEqual(shortlist, [1, 100])
        self.assertEqual(vacancies, [1, 1, 100, 100])


if __name__ == "__main__":
    unittest.main()
