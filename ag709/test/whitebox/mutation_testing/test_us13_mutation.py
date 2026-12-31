"""US13 white-box tests for apply_vacancy_filters.

Technique: Mutation Testing
Tool: unittest.

The decision numbers match the comments in jobfinder/search.py.
Decision 9 calls _pays_at_least, where the changes for M4, M5,
M6 and M8 are made.

Mutant  Decision  Operator  Original                Changed to
M1      1         COR       == "" and minimum_      == "" or minimum_
                            salary == 0             salary == 0
M2      5         ROR       minimum_salary < 0      minimum_salary <= 0
M3      7         SVR       _passes(...,            _passes(...,
                            arrangement)            contract_type)
M4      9         ROR       _to_penny(pay[1])       _to_penny(pay[1])
                            >= amount               > amount
M5      9         SVR       _to_penny(pay[1])       _to_penny(pay[0])
                            >= amount               >= amount
M6      9         UOI       pay is None             not pay is None
M7      8         SVR       _passes(...,            _passes(...,
                            contract_type)          location)
M8      9         ROR       amount == 0             amount <= 0
M9      5         ABS       minimum_salary < 0      abs(minimum_salary) < 0

K marks a test that fails on the mutant.

        T1   T2   T3   T4   T5   T6
M1      K    -    -    -    -    K
M2      K    -    -    -    -    -
M3      -    K    -    -    -    -
M4      -    -    K    -    -    -
M5      -    -    -    K    -    -
M6      -    K    K    K    K    -
M7      K    -    K    K    K    -
M8      -    -    -    -    -    -
M9      -    -    -    -    -    K

Decision 5 rejects negative salaries before _pays_at_least runs.
Only zero can still pass "<= 0", so M8 is equivalent to "== 0".

M9 (ABS) turns -1 into 1 and misses the error. Only T6 tries a
negative minimum, so it's the only test that kills M9.

Mutation score = killed / (total - equivalent) = 8 / (9 - 1) = 100%

The branch_testing tests reach 100% branch coverage but miss M4 and M5
because their pay figures sit well above or below the minimum. T3
catches M4 by setting the minimum at the top of the pay range. T4
catches M5 by placing it inside the range.
AOR was not used because every + in the function joins text or lists.

Expected results on the real code:
T1  "1 of 2 vacancies match", only V1
T2  "1 of 2 vacancies match", only V1
T3  "1 of 1 vacancies match", V1
T4  "1 of 1 vacancies match", V1
T5  "1 of 2 vacancies match", only V2
T6  Error: the minimum salary cannot be negative

Actual results: 6/6 passed.
"""
import unittest

from jobfinder.search import apply_vacancy_filters

LOCATIONS = ["Leicester", "Nottingham"]


def vacancy(vacancy_id, location, arrangement, pay_min, pay_max):
    return {"id": vacancy_id, "location": location,
            "arrangement": arrangement, "contract_type": "permanent",
            "pay_min": pay_min, "pay_max": pay_max, "pay_unit": "year"}


class TestApplyVacancyFiltersMutation(unittest.TestCase):

    def test_1_only_a_location_filter(self):
        # A minimum of 0 switches off the salary filter.
        vacancies = [vacancy("V1", "Leicester", "hybrid", 31000, 34000),
                     vacancy("V2", "Nottingham", "hybrid", 31000, 34000)]
        actual = apply_vacancy_filters(vacancies, LOCATIONS, "Leicester",
                                       "", "", 0)
        self.assertEqual(("1 of 2 vacancies match", [vacancies[0]]), actual)

    def test_2_arrangement_filter_without_a_contract_filter(self):
        vacancies = [vacancy("V1", "Leicester", "hybrid", 31000, 34000),
                     vacancy("V2", "Leicester", "remote", 31000, 34000)]
        actual = apply_vacancy_filters(vacancies, LOCATIONS, "", "hybrid",
                                       "", 30000)
        self.assertEqual(("1 of 2 vacancies match", [vacancies[0]]), actual)

    def test_3_top_pay_is_exactly_the_minimum(self):
        # A salary of exactly £30,000 meets a £30,000 minimum.
        vacancies = [vacancy("V1", "Leicester", "hybrid", 30000, 30000)]
        actual = apply_vacancy_filters(vacancies, LOCATIONS, "Leicester",
                                       "", "", 30000)
        self.assertEqual(("1 of 1 vacancies match", vacancies), actual)

    def test_4_minimum_is_inside_the_pay_range(self):
        # £28,000 falls short but the job pays up to £32,000.
        vacancies = [vacancy("V1", "Leicester", "hybrid", 28000, 32000)]
        actual = apply_vacancy_filters(vacancies, LOCATIONS, "Leicester",
                                       "", "", 30000)
        self.assertEqual(("1 of 1 vacancies match", vacancies), actual)

    def test_5_pay_not_shown(self):
        # V1 shows no pay, so it fails a positive salary filter.
        vacancies = [vacancy("V1", "Leicester", "hybrid", 0, 0),
                     vacancy("V2", "Leicester", "hybrid", 31000, 34000)]
        actual = apply_vacancy_filters(vacancies, LOCATIONS, "Leicester",
                                       "", "", 30000)
        self.assertEqual(("1 of 2 vacancies match", [vacancies[1]]), actual)

    def test_6_negative_minimum_salary(self):
        # Even with the other filters blank, -1 is invalid.
        vacancies = [vacancy("V1", "Leicester", "hybrid", 31000, 34000)]
        actual = apply_vacancy_filters(vacancies, LOCATIONS, "", "", "", -1)
        self.assertEqual(("Error: the minimum salary cannot be negative",
                          []), actual)


if __name__ == "__main__":
    unittest.main()
