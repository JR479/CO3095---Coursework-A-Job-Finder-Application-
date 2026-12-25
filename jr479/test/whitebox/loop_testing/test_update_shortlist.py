"""US19 white-box loop testing.

Adapted from the shared test-plan pattern in
rs865/test/whitebox/loop_testing/test_sign_in.py.
US19 has no loop of its own, so the two search loops exercised by
update_shortlist are tested: find_by_id and _find_entry.

Cover zero, one, two, typical and many passes, including early exits.
There is no specified maximum list size, so 100 is a representative
large input rather than a maximum.
"""
import unittest
from copy import deepcopy

from jobfinder.applications import update_shortlist


class CountingList(list):
    """Count the records visited without changing the production loops."""

    def __init__(self, records):
        super().__init__(records)
        self.visits = 0

    def __iter__(self):
        for record in super().__iter__():
            self.visits += 1
            yield record


def make_vacancy(number):
    return {"id": f"V{number}", "title": f"Role {number}",
            "organisation": "Example Ltd", "status": "published"}


def make_vacancies(count):
    return [make_vacancy(number) for number in range(1, count + 1)]


def make_shortlist(count):
    return [{"vacancy_id": vacancy["id"], "priority": 3,
             "notes": "Interested", "archived": False,
             "applied": False, "saved": vacancy}
            for vacancy in make_vacancies(count)]


class TestFindByIdLoop(unittest.TestCase):
    """Loop: for record in records (inside find_by_id)."""

    def check_search(self, count, target, expected_visits, found):
        vacancies = CountingList(make_vacancies(count))
        shortlist = []
        message = update_shortlist(shortlist, "add", f"V{target}", 3,
                                   "Interested", vacancies, [])

        self.assertEqual(vacancies.visits, expected_visits)
        if found:
            self.assertEqual(message, f"Shortlist updated (add V{target})")
            self.assertEqual(shortlist, [
                {"vacancy_id": f"V{target}", "priority": 3,
                 "notes": "Interested", "archived": False,
                 "applied": False, "saved": make_vacancy(target)}
            ])
        else:
            self.assertEqual(message, "Error: that vacancy does not exist")
            self.assertEqual(shortlist, [])

    def test_LT01_zero_passes(self):
        self.check_search(0, 1, 0, False)

    def test_LT02_one_pass_no_match(self):
        self.check_search(1, 2, 1, False)

    def test_LT03_one_pass_match(self):
        self.check_search(1, 1, 1, True)

    def test_LT04_two_passes_match_on_second(self):
        self.check_search(2, 2, 2, True)

    def test_LT05_two_passes_no_match(self):
        self.check_search(2, 3, 2, False)

    def test_LT06_typical_list_match_in_middle(self):
        self.check_search(5, 3, 3, True)

    def test_LT07_many_passes_match_last(self):
        self.check_search(100, 100, 100, True)

    def test_LT08_many_passes_no_match(self):
        self.check_search(100, 101, 100, False)

    def test_LT09_many_entries_match_first_early_exit(self):
        self.check_search(100, 1, 1, True)


class TestFindShortlistEntryLoop(unittest.TestCase):
    """Loop: for entry in shortlist (inside _find_entry)."""

    def check_search(self, count, target, expected_visits, found):
        initial = make_shortlist(count)
        expected = deepcopy(initial)
        shortlist = CountingList(initial)
        # Keep the vacancy present so the shortlist lookup is isolated.
        vacancies = [make_vacancy(target)]

        message = update_shortlist(shortlist, "annotate", f"V{target}", 3,
                                   "Updated notes", vacancies, [])
        self.assertEqual(shortlist.visits, expected_visits)

        if found:
            self.assertEqual(message, f"Shortlist updated (annotate V{target})")
            expected[target - 1]["notes"] = "Updated notes"
        else:
            self.assertEqual(message,
                             "Error: there is nothing on your shortlist to annotate")

        # All other entries must remain unchanged.
        self.assertEqual(shortlist, expected)

    def test_LT10_zero_passes(self):
        self.check_search(0, 1, 0, False)

    def test_LT11_one_pass_no_match(self):
        self.check_search(1, 2, 1, False)

    def test_LT12_one_pass_match(self):
        self.check_search(1, 1, 1, True)

    def test_LT13_two_passes_match_on_second(self):
        self.check_search(2, 2, 2, True)

    def test_LT14_two_passes_no_match(self):
        self.check_search(2, 3, 2, False)

    def test_LT15_typical_list_match_in_middle(self):
        self.check_search(5, 3, 3, True)

    def test_LT16_many_passes_match_last(self):
        self.check_search(100, 100, 100, True)

    def test_LT17_many_passes_no_match(self):
        self.check_search(100, 101, 100, False)

    def test_LT18_many_entries_match_first_early_exit(self):
        self.check_search(100, 1, 1, True)


if __name__ == "__main__":
    unittest.main()
