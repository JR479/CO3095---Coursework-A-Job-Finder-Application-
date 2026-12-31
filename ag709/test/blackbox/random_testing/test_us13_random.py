"""US13 black-box tests for apply_vacancy_filters.

Technique: Random Testing
Tools: Python random and unittest.

Test 1 checks each job against the filters. Test 2 adds a minimum
salary to the same search. This can remove jobs but should never add
any.
  - a list of 0 to 12 vacancies
  - locations from Leicester, Nottingham and London
  - the three work arrangements and the two contract types
  - pay of £20,000 to £60,000 a year in steps of £1,000, or 0 for a
    vacancy that does not show its pay (about one in five)
  - each filter is left blank about half of the time (test 1)
A fixed seed gives the same sequence of inputs on each run.

Expected results, for every one of the 200 random inputs:
  test 1  a vacancy is listed exactly when it passes every filter that
          was chosen, and the listed vacancies keep their order
  test 2  adding the salary filter to a search never lists a vacancy
          that the search without it left out

Actual results: 2/2 passed.
"""
import random
import unittest

from jobfinder.search import apply_vacancy_filters

RUNS = 200
SEED = 3095
LOCATIONS = ["Leicester", "Nottingham", "London"]
ARRANGEMENTS = ["on-site", "hybrid", "remote"]
CONTRACTS = ["permanent", "fixed-term"]


def pick_one(items):
    """Pick one item at random."""
    return items[random.randint(0, len(items) - 1)]


def random_vacancies():
    vacancies = []
    for number in range(random.randint(0, 12)):
        pay = random.randint(20, 60) * 1000
        if random.randint(1, 5) == 1:
            pay = 0
        vacancies.append({"id": "V" + str(number),
                          "location": pick_one(LOCATIONS),
                          "arrangement": pick_one(ARRANGEMENTS),
                          "contract_type": pick_one(CONTRACTS),
                          "pay_min": pay, "pay_max": pay,
                          "pay_unit": "year"})
    return vacancies


def random_filter(choices):
    """Leave the filter blank about half the time. Otherwise pick a
    value."""
    if random.randint(1, 2) == 1:
        return ""
    return pick_one(choices)


def random_salary():
    if random.randint(1, 2) == 1:
        return 0
    return random.randint(20, 60) * 1000


def passes(vacancy, location, arrangement, contract_type, salary):
    """Check one job against the filters to work out the expected
    result."""
    if location != "" and vacancy["location"] != location:
        return False
    if arrangement != "" and vacancy["arrangement"] != arrangement:
        return False
    if contract_type != "" and vacancy["contract_type"] != contract_type:
        return False
    if salary > 0 and vacancy["pay_max"] < salary:
        return False
    return True


class TestApplyVacancyFiltersRandom(unittest.TestCase):

    def test_listed_exactly_when_every_chosen_filter_is_passed(self):
        random.seed(SEED)
        for run in range(RUNS):
            vacancies = random_vacancies()
            location = random_filter(LOCATIONS)
            arrangement = random_filter(ARRANGEMENTS)
            contract_type = random_filter(CONTRACTS)
            salary = random_salary()
            expected = []
            for vacancy in vacancies:
                if passes(vacancy, location, arrangement, contract_type,
                          salary):
                    expected.append(vacancy)
            message, matches = apply_vacancy_filters(
                vacancies, LOCATIONS, location, arrangement, contract_type,
                salary)
            self.assertEqual(expected, matches)

    def test_salary_filter_never_adds_a_vacancy(self):
        random.seed(SEED)
        for run in range(RUNS):
            vacancies = random_vacancies()
            location = pick_one(LOCATIONS)
            arrangement = random_filter(ARRANGEMENTS)
            salary = random.randint(20, 60) * 1000
            without = apply_vacancy_filters(vacancies, LOCATIONS, location,
                                            arrangement, "", 0)[1]
            with_salary = apply_vacancy_filters(vacancies, LOCATIONS,
                                                location, arrangement, "",
                                                salary)[1]
            for vacancy in with_salary:
                self.assertIn(vacancy, without)


if __name__ == "__main__":
    unittest.main()
