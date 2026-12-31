"""US13 white-box tests for apply_vacancy_filters.

Technique: Statement Testing
Tools: unittest and coverage.py for statement coverage

Tests 1 to 6 cover apply_vacancy_filters. Test 7 checks the helpers with
only the location set.
  tests 1 to 5  the return after each of decisions 1 to 5
  test 6        the loop, with six vacancies. The first four each
                reach a different "continue" (decisions 6 to 9) and
                the fifth is added to the matches
V6 in test 6 has no pay listed, so _pays_at_least rules it out. In test
7, _passes accepts a blank filter and _pays_at_least accepts a minimum of
zero. This lets V1 through without a pay figure.

Expected results:
  test 1  every vacancy is listed
  test 2  error, Derby is not a known location
  test 3  error, office is not a work arrangement
  test 4  error, casual is not a contract type
  test 5  error, the minimum salary cannot be negative
  test 6  "1 of 6 vacancies match" and only V5 is listed
  test 7  "1 of 2 vacancies match" and only V1 is listed

Actual results: 7/7 passed.
"""
import unittest

from jobfinder.search import apply_vacancy_filters

LOCATIONS = ["Leicester", "Nottingham"]


def vacancy(vacancy_id, location, arrangement, contract_type, pay_max):
    return {"id": vacancy_id, "location": location,
            "arrangement": arrangement, "contract_type": contract_type,
            "pay_min": 0, "pay_max": pay_max, "pay_unit": "year"}


class TestApplyVacancyFiltersStatement(unittest.TestCase):

    def test_1_no_filters(self):
        vacancies = [vacancy("V1", "Leicester", "hybrid", "permanent", 0)]
        self.assertEqual(("No filters chosen, so every vacancy is listed",
                          vacancies),
                         apply_vacancy_filters(vacancies, LOCATIONS, "", "",
                                               "", 0))

    def test_2_unknown_location(self):
        self.assertEqual(("Error: 'Derby' is not a known location", []),
                         apply_vacancy_filters([], LOCATIONS, "Derby", "",
                                               "", 0))

    def test_3_unknown_arrangement(self):
        self.assertEqual(("Error: 'office' is not a work arrangement", []),
                         apply_vacancy_filters([], LOCATIONS, "", "office",
                                               "", 0))

    def test_4_unknown_contract_type(self):
        self.assertEqual(("Error: 'casual' is not a contract type", []),
                         apply_vacancy_filters([], LOCATIONS, "", "",
                                               "casual", 0))

    def test_5_negative_salary(self):
        self.assertEqual(("Error: the minimum salary cannot be negative",
                          []),
                         apply_vacancy_filters([], LOCATIONS, "", "", "",
                                               -100))

    def test_6_each_filter_leaves_a_vacancy_out(self):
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
        # Only the location matters here.
        vacancies = [vacancy("V1", "Leicester", "remote", "fixed-term", 0),
                     vacancy("V2", "Nottingham", "remote", "fixed-term", 0)]
        self.assertEqual(("1 of 2 vacancies match", [vacancies[0]]),
                         apply_vacancy_filters(vacancies, LOCATIONS,
                                               "Leicester", "", "", 0))


if __name__ == "__main__":
    unittest.main()
