"""US13 white-box tests for apply_vacancy_filters.

Technique: Condition Testing
Tools: unittest and coverage.py for the coverage report

Tests 1 and 2 leave the same three text filters blank. At £0, the
function lists every job. At -£1, it gets past decision 1 and returns an
error at decision 5. A dash means A was false, so Python skipped B.

Decision 1   A: the three text filters are blank   B: minimum_salary == 0
Decision 2   C: location is not a known location (capitals ignored)
Decision 3   D: arrangement is not a work arrangement
Decision 4   E: contract_type is not a contract type
Decision 5   F: minimum_salary < 0
Decision 6   G: the vacancy is in a different location (capitals ignored)
Decision 7   H: the vacancy has a different arrangement
Decision 8   I: the vacancy has a different contract type
Decision 9   J: the vacancy does not pay enough

Test   Conditions
1      A true,  B true
2      A true,  B false, C D E false, F true
3      A false, B -,     C true
4      C false, D true
5      D false, E true
6      E false, F false, G true (V1) and G false (V2).
       A blank entry in the list of places is skipped.
7      H true (V1) and H false (V2)
8      I true (V1) and I false (V2)
9      J true (V1, and V3 because it shows no pay) and J false (V2)

Test      Expected result
1         every vacancy is listed
2 to 5    an error message
6 to 8    "1 of 2 vacancies match", only V2
9         "1 of 3 vacancies match", only V2

Actual results: 9/9 passed.
"""
import unittest

from jobfinder.search import apply_vacancy_filters

LOCATIONS = ["Leicester", "Nottingham"]


def vacancy(vacancy_id, location, arrangement, contract_type, pay_max):
    return {"id": vacancy_id, "location": location,
            "arrangement": arrangement, "contract_type": contract_type,
            "pay_min": 0, "pay_max": pay_max, "pay_unit": "year"}


V2 = vacancy("V2", "Leicester", "hybrid", "permanent", 35000)


class TestApplyVacancyFiltersCondition(unittest.TestCase):

    def test_1_no_text_filter_and_no_salary(self):
        self.assertEqual(("No filters chosen, so every vacancy is listed",
                          [V2]),
                         apply_vacancy_filters([V2], LOCATIONS, "", "", "",
                                               0))

    def test_2_no_text_filter_but_a_negative_salary(self):
        self.assertEqual(("Error: the minimum salary cannot be negative",
                          []),
                         apply_vacancy_filters([V2], LOCATIONS, "", "", "",
                                               -1))

    def test_3_location_not_known(self):
        self.assertEqual(("Error: 'Derby' is not a known location", []),
                         apply_vacancy_filters([V2], LOCATIONS, "Derby", "",
                                               "", 0))

    def test_4_arrangement_not_allowed(self):
        self.assertEqual(("Error: 'office' is not a work arrangement", []),
                         apply_vacancy_filters([V2], LOCATIONS, "Leicester",
                                               "office", "", 0))

    def test_5_contract_type_not_allowed(self):
        self.assertEqual(("Error: 'casual' is not a contract type", []),
                         apply_vacancy_filters([V2], LOCATIONS, "Leicester",
                                               "hybrid", "casual", 0))

    def test_6_location_condition(self):
        v1 = vacancy("V1", "Nottingham", "hybrid", "permanent", 35000)
        self.assertEqual(("1 of 2 vacancies match", [V2]),
                         apply_vacancy_filters([v1, V2], [None] + LOCATIONS,
                                               "Leicester", "hybrid",
                                               "permanent", 0))

    def test_7_arrangement_condition(self):
        v1 = vacancy("V1", "Leicester", "remote", "permanent", 35000)
        self.assertEqual(("1 of 2 vacancies match", [V2]),
                         apply_vacancy_filters([v1, V2], LOCATIONS, "",
                                               "hybrid", "", 0))

    def test_8_contract_condition(self):
        v1 = vacancy("V1", "Leicester", "hybrid", "fixed-term", 35000)
        self.assertEqual(("1 of 2 vacancies match", [V2]),
                         apply_vacancy_filters([v1, V2], LOCATIONS, "", "",
                                               "permanent", 0))

    def test_9_salary_condition(self):
        v1 = vacancy("V1", "Leicester", "hybrid", "permanent", 25000)
        v3 = vacancy("V3", "Leicester", "hybrid", "permanent", 0)
        self.assertEqual(("1 of 3 vacancies match", [V2]),
                         apply_vacancy_filters([v1, V2, v3], LOCATIONS, "",
                                               "", "", 30000))


if __name__ == "__main__":
    unittest.main()
