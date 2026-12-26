"""US20 black-box random testing.
Uses the fixed-seed, constrained random-input pattern from rs865.
Five groups of 40 trials, with fresh data each time.
"""
import random
import unittest
from copy import deepcopy

from jobfinder.applications import compare_shortlisted_vacancies

SEED = 2026
RUNS = 40


def random_case(rng):
    vacancies, shortlist, expected = [], [], {}
    for i in range(1, 7):
        vacancy_id = "V" + str(i)
        status = rng.choice(["published", "closed", "removed"])
        arrangement = rng.choice(["remote", "hybrid", "on-site"])
        unit, factor = rng.choice([("year", 1), ("month", 12),
                                  ("hour", 40 * 50), ("unknown", 0)])
        low = rng.randint(10, 60)
        high = low + rng.randint(1, 20)
        if unit == "year":
            low, high = low * 1000, high * 1000
        elif unit == "month":
            low, high = low * 100, high * 100

        # The generated factor gives the expected annual pay independently.
        pay = (f"£{low * factor:,.0f} to £{high * factor:,.0f} a year"
               if factor else "cannot be compared")
        skills = ["Skill " + str(j) for j in range(rng.randint(0, 3))]
        qualifications = ["Degree"] if rng.choice([True, False]) else []
        deadline = rng.choice(["", "2027-01-15", "2027-02-20"])
        vacancy = {"id": vacancy_id, "title": "Role " + str(i),
                   "status": "published" if status == "removed" else status,
                   "arrangement": arrangement, "pay_min": low,
                   "pay_max": high, "pay_unit": unit, "weekly_hours": 40,
                   "paid_weeks": 50, "essential_skills": skills,
                   "essential_qualifications": qualifications,
                   "deadline": deadline}
        if status != "removed":
            vacancies.append(deepcopy(vacancy))
        shortlist.append({"vacancy_id": vacancy_id,
                          "archived": rng.choice([True, False]),
                          "saved": deepcopy(vacancy)})
        total = len(skills) + len(qualifications)
        expected[vacancy_id] = {
            "id": vacancy_id, "title": vacancy["title"], "arrangement": arrangement,
            "status": {"published": "open", "closed": "CLOSED",
                       "removed": "REMOVED"}[status],
            "pay": pay, "requirements": f"{total} essential" if total else "none listed",
            "deadline": deadline or "no deadline given"
        }
    return vacancies, shortlist, expected


class TestCompareShortlistRandomTesting(unittest.TestCase):

    def setUp(self):
        self.rng = random.Random(SEED)

    def check(self, selected, vacancies, shortlist, include_archived, expected):
        before = deepcopy((shortlist, vacancies))
        result = compare_shortlisted_vacancies(
            selected, shortlist, vacancies, include_archived)
        self.assertEqual(result, expected)
        self.assertEqual((shortlist, vacancies), before)

    def test_RT01_valid_comparisons_40_trials(self):
        for trial in range(1, RUNS + 1):
            vacancies, shortlist, expected = random_case(self.rng)
            selected = self.rng.sample(list(expected), self.rng.randint(2, 4))
            # Both inclusion settings can be tested without creating an error.
            archived = any(e["archived"] for e in shortlist
                           if e["vacancy_id"] in selected)
            include = archived or self.rng.choice([True, False])
            result = (f"Comparing {len(selected)} vacancies",
                      [expected[v] for v in selected])
            with self.subTest(trial=trial, selected=selected):
                self.check(selected, vacancies, shortlist, include, result)

    def test_RT02_invalid_selection_sizes_40_trials(self):
        for trial in range(1, RUNS + 1):
            vacancies, shortlist, expected = random_case(self.rng)
            count = self.rng.choice([0, 1, 5, 6])
            selected = self.rng.sample(list(expected), count)
            message = ("Error: choose at least two vacancies to compare" if count < 2
                       else "Error: no more than four vacancies can be compared")
            with self.subTest(trial=trial, count=count):
                self.check(selected, vacancies, shortlist, True, (message, []))

    def test_RT03_duplicate_ids_40_trials(self):
        for trial in range(1, RUNS + 1):
            vacancies, shortlist, expected = random_case(self.rng)
            selected = self.rng.sample(list(expected), self.rng.randint(1, 3))
            duplicate = self.rng.choice(selected)
            selected.append(duplicate)
            with self.subTest(trial=trial, selected=selected):
                self.check(selected, vacancies, shortlist, True,
                           (f"Error: {duplicate} was chosen twice", []))

    def test_RT04_missing_shortlist_entry_40_trials(self):
        for trial in range(1, RUNS + 1):
            vacancies, shortlist, expected = random_case(self.rng)
            selected = self.rng.sample(list(expected), self.rng.randint(2, 4))
            missing = self.rng.choice(selected)
            shortlist = [e for e in shortlist if e["vacancy_id"] != missing]
            with self.subTest(trial=trial, missing=missing):
                self.check(selected, vacancies, shortlist, True,
                           (f"Error: {missing} is not on your shortlist", []))

    def test_RT05_archived_excluded_40_trials(self):
        for trial in range(1, RUNS + 1):
            vacancies, shortlist, expected = random_case(self.rng)
            selected = self.rng.sample(list(expected), self.rng.randint(2, 4))
            archived = self.rng.choice(selected)
            for entry in shortlist:
                entry["archived"] = entry["vacancy_id"] == archived
            message = (f"Error: {archived} is archived. Choose to include archived "
                       "entries to compare it")
            with self.subTest(trial=trial, archived=archived):
                self.check(selected, vacancies, shortlist, False, (message, []))


if __name__ == "__main__":
    unittest.main()
