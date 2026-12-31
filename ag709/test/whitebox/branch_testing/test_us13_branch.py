"""US13 white-box tests for apply_vacancy_filters.

Technique: Branch Testing
Tools: unittest and coverage.py with --branch

The numbers match the decisions in search.py. Test 6 gives each filter at
least one job to keep and one to skip. The loop ends after V6, so this
test already covers the exit that an empty list would take.

Test                      Branches taken
1 no filters              1T
2 unknown location        1F, 2T
3 unknown arrangement     2F, 3T
4 unknown contract        3F, 4T
5 negative salary         4F, 5T
6 six vacancies           5F, loop entered, 6T, 6F 7T, 7F 8T, 8F 9T,
                          9F, loop left (V6 shows no pay, which is a
                          branch of its own in the helper function
                          _pays_at_least)
7 only a location         the branches for a blank filter in the
                          helper functions _passes and _pays_at_least

Test  Expected result
1     every vacancy is listed
2     error, Derby is not a known location
3     error, office is not a work arrangement
4     error, casual is not a contract type
5     error, the minimum salary cannot be negative
6     "1 of 6 vacancies match", only V5
7     "1 of 2 vacancies match", only V1

Actual results: 7/7 passed.
"""
import unittest

from jobfinder.search import apply_vacancy_filters

LOCATIONS = ["Leicester", "Nottingham"]


def vacancy(vacancy_id, location, arrangement, contract_type, pay_max):
    return {"id": vacancy_id, "location": location,
            "arrangement": arrangement, "contract_type": contract_type,
            "pay_min": 0, "pay_max": pay_max, "pay_unit": "year"}


class TestApplyVacancyFiltersBranch(unittest.TestCase):

    def test_1_no_filters(self):
        vacancies = [vacancy("V1", "Leicester", "hybrid", "permanent", 0)]
        self.assertEqual(("No filters chosen, so every vacancy is listed",
                          vacancies),
                         apply_vacancy_filters(vacancies, LOCATIONS, "", "",
                                               "", 0))

    def test_2_unknown_location(self):
        self.assertEqual(("Error: 'Derby' is not a known location", []),
                         apply_vacancy_filters([], LOCATIONS, "Derby",
                                               "hybrid", "permanent", 0))

    def test_3_unknown_arrangement(self):
        self.assertEqual(("Error: 'office' is not a work arrangement", []),
                         apply_vacancy_filters([], LOCATIONS, "Leicester",
                                               "office", "permanent", 0))

    def test_4_unknown_contract_type(self):
        self.assertEqual(("Error: 'casual' is not a contract type", []),
                         apply_vacancy_filters([], LOCATIONS, "Leicester",
                                               "hybrid", "casual", 0))

    def test_5_negative_salary(self):
        self.assertEqual(("Error: the minimum salary cannot be negative",
                          []),
                         apply_vacancy_filters([], LOCATIONS, "Leicester",
                                               "hybrid", "permanent", -1))

    def test_6_six_vacancies(self):
        vacancies = [
            vacancy("V1", "Nottingham", "hybrid", "permanent", 35000),
            vacancy("V2", "Leicester", "remote", "permanent", 35000),
            vacancy("V3", "Leicester", "hybrid", "fixed-term", 35000),
            vacancy("V4", "Leicester", "hybrid", "permanent", 25000),
            vacancy("V5", "Leicester", "hybrid", "permanent", 35000),
            vacancy("V6", "Leicester", "hybrid", "permanent", 0)]
        actual = apply_vacancy_filters(vacancies, LOCATIONS, "Leicester",
                                       "hybrid", "permanent", 30000)
        self.assertEqual(("1 of 6 vacancies match", [vacancies[4]]), actual)

    def test_7_only_a_location(self):
        # Without a salary filter, V1 still matches Leicester.
        vacancies = [vacancy("V1", "Leicester", "on-site", "permanent", 0),
                     vacancy("V2", "Nottingham", "on-site", "permanent", 0)]
        self.assertEqual(("1 of 2 vacancies match", [vacancies[0]]),
                         apply_vacancy_filters(vacancies, LOCATIONS,
                                               "Leicester", "", "", 0))


if __name__ == "__main__":
    unittest.main()
