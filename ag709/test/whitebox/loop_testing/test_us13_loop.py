"""US13 white-box tests for apply_vacancy_filters.

Technique: Loop Testing
Tools: unittest and coverage.py for the coverage report

The loop checks one vacancy per pass. The tests search for Leicester in
lists of 0, 1, 2 and 5 vacancies (m = 5). There is no fixed limit n for
the n-1, n and n+1 cases.

In the longest list, V1, V3 and V5 are in Leicester. V2 and V4 are in
Nottingham. Each "continue" should skip the Nottingham job and carry on
to the next Leicester job, keeping the matches in order.

Passes            Expected result
0                 "0 of 0 vacancies match"
1 (V1)            "1 of 1 vacancies match", V1
2 (V1, V2)        "1 of 2 vacancies match", V1 (the V2 pass ends at
                  decision 6)
5                 "3 of 5 vacancies match", V1, V3 and V5 in that order

Actual results: 4/4 passed.
"""
import unittest

from jobfinder.search import apply_vacancy_filters

LOCATIONS = ["Leicester", "Nottingham"]


def vacancy(vacancy_id, location):
    return {"id": vacancy_id, "location": location, "arrangement": "hybrid",
            "contract_type": "permanent"}


V1 = vacancy("V1", "Leicester")
V2 = vacancy("V2", "Nottingham")
V3 = vacancy("V3", "Leicester")
V4 = vacancy("V4", "Nottingham")
V5 = vacancy("V5", "Leicester")


def search(vacancies):
    return apply_vacancy_filters(vacancies, LOCATIONS, "Leicester", "", "",
                                 0)


class TestApplyVacancyFiltersLoop(unittest.TestCase):

    def test_loop_skipped(self):
        self.assertEqual(("0 of 0 vacancies match", []), search([]))

    def test_one_pass(self):
        self.assertEqual(("1 of 1 vacancies match", [V1]), search([V1]))

    def test_two_passes(self):
        self.assertEqual(("1 of 2 vacancies match", [V1]), search([V1, V2]))

    def test_five_passes(self):
        self.assertEqual(("3 of 5 vacancies match", [V1, V3, V5]),
                         search([V1, V2, V3, V4, V5]))


if __name__ == "__main__":
    unittest.main()
