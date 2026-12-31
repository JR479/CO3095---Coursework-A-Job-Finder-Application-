"""US13 black-box tests for apply_vacancy_filters.

Technique: Category Partition Method
Tools: TSLGenerator for the frames, unittest for the tests

TSLgenerator-linux us13_categories.txt -o us13_frames.tsl

Each of the 13 frames has a test with the same number.

The search starts with permanent, on-site jobs in Leicester and no
minimum salary. Most <error> and <single> frames change one filter.
Frame 7 switches to London and sets a £30,000 minimum to check what
happens when V5 gives no pay figure.
  V1  Leicester   on-site  permanent   up to £34,000 a year
  V2  Nottingham  on-site  permanent   up to £38,000 a year
  V3  Leicester   hybrid   permanent   up to £31,000 a year
  V4  Leicester   on-site  fixed-term  up to £33,000 a year
  V5  London      on-site  permanent   no pay shown

Frame            Expected result
1, 3, 5 and 6    an error message and no vacancies
2                V1 and V3 (any arrangement)
4                V1 and V4 (any contract)
7                nothing, V5 passes the other filters but shows no pay
8                V1, V2 and V5
9                V1 and V2
10               nothing
11 and 12        V1
13               nothing

Actual results: 13/13 passed.
"""
import unittest

from jobfinder.search import apply_vacancy_filters

LOCATIONS = ["Leicester", "Nottingham", "London"]


def vacancy(vacancy_id, location, arrangement, contract_type, pay_max):
    return {"id": vacancy_id, "location": location,
            "arrangement": arrangement, "contract_type": contract_type,
            "pay_min": 0, "pay_max": pay_max, "pay_unit": "year"}


VACANCIES = [vacancy("V1", "Leicester", "on-site", "permanent", 34000),
             vacancy("V2", "Nottingham", "on-site", "permanent", 38000),
             vacancy("V3", "Leicester", "hybrid", "permanent", 31000),
             vacancy("V4", "Leicester", "on-site", "fixed-term", 33000),
             vacancy("V5", "London", "on-site", "permanent", 0)]


def search(location, arrangement, contract_type, minimum_salary):
    """Return the search message and the IDs of the matching jobs."""
    message, matches = apply_vacancy_filters(
        VACANCIES, LOCATIONS, location, arrangement, contract_type,
        minimum_salary)
    found = []
    for match in matches:
        found.append(match["id"])
    return message, found


class TestApplyVacancyFiltersCategoryPartition(unittest.TestCase):

    def test_frame_1_location_not_known(self):
        # Test Case 1 <error>  Location filter: not a known location
        self.assertEqual(("Error: 'Derby' is not a known location", []),
                         search("Derby", "on-site", "permanent", 0))

    def test_frame_2_arrangement_blank(self):
        # Test Case 2 <single>  Arrangement filter: blank
        self.assertEqual(("2 of 5 vacancies match", ["V1", "V3"]),
                         search("Leicester", "", "permanent", 0))

    def test_frame_3_arrangement_something_else(self):
        # Test Case 3 <error>  Arrangement filter: something else
        self.assertEqual(("Error: 'office' is not a work arrangement", []),
                         search("Leicester", "office", "permanent", 0))

    def test_frame_4_contract_blank(self):
        # Test Case 4 <single>  Contract filter: blank
        self.assertEqual(("2 of 5 vacancies match", ["V1", "V4"]),
                         search("Leicester", "on-site", "", 0))

    def test_frame_5_contract_something_else(self):
        # Test Case 5 <error>  Contract filter: something else
        self.assertEqual(("Error: 'casual' is not a contract type", []),
                         search("Leicester", "on-site", "casual", 0))

    def test_frame_6_salary_less_than_0(self):
        # Test Case 6 <error>  Minimum salary: less than 0
        self.assertEqual(("Error: the minimum salary cannot be negative",
                          []), search("Leicester", "on-site", "permanent",
                                      -1))

    def test_frame_7_pay_not_shown(self):
        # Test Case 7 <single>  Vacancy pay: not shown
        self.assertEqual(("0 of 5 vacancies match", []),
                         search("London", "on-site", "permanent", 30000))

    def test_frame_8_any_location_no_salary(self):
        # Test Case 8 (Key = 1.2.2.1.1.)
        self.assertEqual(("3 of 5 vacancies match", ["V1", "V2", "V5"]),
                         search("", "on-site", "permanent", 0))

    def test_frame_9_any_location_pay_reaches_minimum(self):
        # Test Case 9 (Key = 1.2.2.2.2.)
        self.assertEqual(("2 of 5 vacancies match", ["V1", "V2"]),
                         search("", "on-site", "permanent", 34000))

    def test_frame_10_any_location_pay_below_minimum(self):
        # Test Case 10 (Key = 1.2.2.2.3.)
        self.assertEqual(("0 of 5 vacancies match", []),
                         search("", "on-site", "permanent", 40000))

    def test_frame_11_known_location_no_salary(self):
        # Test Case 11 (Key = 2.2.2.1.1.)
        self.assertEqual(("1 of 5 vacancies match", ["V1"]),
                         search("Leicester", "on-site", "permanent", 0))

    def test_frame_12_known_location_pay_reaches_minimum(self):
        # Test Case 12 (Key = 2.2.2.2.2.)
        self.assertEqual(("1 of 5 vacancies match", ["V1"]),
                         search("Leicester", "on-site", "permanent", 30000))

    def test_frame_13_known_location_pay_below_minimum(self):
        # Test Case 13 (Key = 2.2.2.2.3.)
        self.assertEqual(("0 of 5 vacancies match", []),
                         search("Leicester", "on-site", "permanent", 35000))


if __name__ == "__main__":
    unittest.main()
