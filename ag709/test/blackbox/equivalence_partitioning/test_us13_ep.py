"""US13 black-box tests for apply_vacancy_filters.

Technique: Equivalence Partitioning
Tools: unittest and coverage.py

Each class has one example. All but EC14 and EC15 use these four
vacancies.
  V1  Leicester   on-site  permanent   £30,000 to £34,000 a year
  V2  Nottingham  hybrid   fixed-term  £2,200 to £2,400 a month
  V3  Leicester   remote   permanent   £18 to £22 an hour, 35 hours
  V4  London      on-site  fixed-term  no pay shown
The known locations are Leicester, Nottingham and London.

Class  Input                                    Expected result
EC1    no filter chosen                         all four listed
EC2    location that is known, in any capitals  V1 and V3
EC3    location that is not known               error
EC4    arrangement that is allowed              V1 and V4
EC5    arrangement that is not allowed          error
EC6    contract type that is allowed            V2 and V4
EC7    contract type that is not allowed        error
EC8    minimum salary below 0                   error
EC9    yearly pay that reaches the minimum      V1 is listed
EC10   monthly pay below the minimum            V2 is left out, because
                                                £2,400 x 12 = £28,800
EC11   hourly pay that reaches the minimum      V3 is listed, because
                                                £22 x 35 x 52 = £40,040
EC12   salary filter, vacancy shows no pay      V4 is left out
EC13   filters that no vacancy passes           nothing listed
EC14   salary filter, vacancy gives only its    listed, because £34,000
       lowest pay (£34,000)                     counts as its top pay
EC15   missing location on a vacancy or in     ignored by the location
       the list of known locations              filter, listed without one

A £30,000 minimum tests EC9 to EC12 in one search. V1 (yearly) and
V3 (hourly) qualify. V2 (monthly) falls short and V4 has no pay
listed. Each of the other classes has its own test.

Actual results: 12/12 passed.
"""
import unittest

from jobfinder.search import apply_vacancy_filters

LOCATIONS = ["Leicester", "Nottingham", "London"]


def make_vacancies():
    return [{"id": "V1", "location": "Leicester", "arrangement": "on-site",
             "contract_type": "permanent", "pay_min": 30000,
             "pay_max": 34000, "pay_unit": "year"},
            {"id": "V2", "location": "Nottingham", "arrangement": "hybrid",
             "contract_type": "fixed-term", "pay_min": 2200,
             "pay_max": 2400, "pay_unit": "month"},
            {"id": "V3", "location": "Leicester", "arrangement": "remote",
             "contract_type": "permanent", "pay_min": 18, "pay_max": 22,
             "pay_unit": "hour", "weekly_hours": 35, "paid_weeks": 52},
            {"id": "V4", "location": "London", "arrangement": "on-site",
             "contract_type": "fixed-term", "pay_min": 0, "pay_max": 0,
             "pay_unit": ""}]


def search(location, arrangement, contract_type, minimum_salary):
    """Return the search message and the IDs of the matching jobs."""
    message, matches = apply_vacancy_filters(
        make_vacancies(), LOCATIONS, location, arrangement, contract_type,
        minimum_salary)
    found = []
    for vacancy in matches:
        found.append(vacancy["id"])
    return message, found


class TestApplyVacancyFiltersEP(unittest.TestCase):

    def test_ec1_no_filter_chosen(self):
        self.assertEqual(("No filters chosen, so every vacancy is listed",
                          ["V1", "V2", "V3", "V4"]), search("", "", "", 0))

    def test_ec2_known_location(self):
        self.assertEqual(("2 of 4 vacancies match", ["V1", "V3"]),
                         search("Leicester", "", "", 0))
        self.assertEqual(("2 of 4 vacancies match", ["V1", "V3"]),
                         search("leicester", "", "", 0))

    def test_ec3_unknown_location(self):
        self.assertEqual(("Error: 'Derby' is not a known location", []),
                         search("Derby", "", "", 0))

    def test_ec4_allowed_arrangement(self):
        self.assertEqual(("2 of 4 vacancies match", ["V1", "V4"]),
                         search("", "on-site", "", 0))

    def test_ec5_arrangement_that_is_not_allowed(self):
        self.assertEqual(("Error: 'from home' is not a work arrangement",
                          []), search("", "from home", "", 0))

    def test_ec6_allowed_contract_type(self):
        self.assertEqual(("2 of 4 vacancies match", ["V2", "V4"]),
                         search("", "", "fixed-term", 0))

    def test_ec7_contract_type_that_is_not_allowed(self):
        self.assertEqual(("Error: 'temporary' is not a contract type", []),
                         search("", "", "temporary", 0))

    def test_ec8_negative_minimum_salary(self):
        self.assertEqual(("Error: the minimum salary cannot be negative",
                          []), search("", "", "", -500))

    def test_ec9_to_ec12_one_vacancy_for_each_kind_of_pay(self):
        # V1 pays up to 34,000 a year, V2 up to 2,400 x 12 = 28,800,
        # V3 up to 22 x 35 x 52 = 40,040 and V4 shows no pay
        self.assertEqual(("2 of 4 vacancies match", ["V1", "V3"]),
                         search("", "", "", 30000))

    def test_ec13_filters_that_nothing_passes(self):
        self.assertEqual(("0 of 4 vacancies match", []),
                         search("London", "remote", "", 0))

    def test_ec14_only_the_lowest_pay_is_given(self):
        # A maximum of 0 means the advert gives no upper figure.
        vacancy = {"id": "V5", "location": "London", "arrangement": "hybrid",
                   "contract_type": "permanent", "pay_min": 34000,
                   "pay_max": 0, "pay_unit": "year"}
        actual = apply_vacancy_filters([vacancy], LOCATIONS, "", "", "",
                                       32000)
        self.assertEqual(("1 of 1 vacancies match", [vacancy]), actual)

    def test_ec15_vacancy_with_no_location(self):
        vacancy = {"id": "V6", "location": None, "arrangement": "remote",
                   "contract_type": "permanent"}
        actual = apply_vacancy_filters([vacancy], [None, "London"], "London",
                                       "", "", 0)
        self.assertEqual(("0 of 1 vacancies match", []), actual)
        actual = apply_vacancy_filters([vacancy], LOCATIONS, "", "remote",
                                       "", 0)
        self.assertEqual(("1 of 1 vacancies match", [vacancy]), actual)


if __name__ == "__main__":
    unittest.main()
