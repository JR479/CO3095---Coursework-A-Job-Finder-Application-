"""US13 black-box tests for apply_vacancy_filters.

Technique: Boundary Value Analysis
Tools: unittest and coverage.py

The four vacancies come from the equivalence partitioning tests. V1
pays up to £34,000 a year. V2 pays up to £2,400 a month (£28,800 a
year). V3 pays up to £22 an hour for 35 hours a week (£40,040 a year).
V4 gives no pay figure. Each test checks one row.

Boundary                        Values tested          Expected
minimum salary around 0         -1 / 0 / 1             error / V4 listed /
(London, where V4 is)                                  V4 left out
minimum salary for V1, which    -500 (low) / 17,000    error / listed /
pays up to £34,000 (the range   (middle) / 33,999 /    listed / listed /
0 to £34,000)                   34,000 / 34,001 /      left out / left out
                                60,000 (high)
V2's top pay of £28,800         28,800 / 28,801        listed / left out
V3's top pay of £40,040         40,040 / 40,041        listed / left out
hourly pay with pence, £16.15   32,300                 listed
for 40 hours and 50 weeks
(£32,300 a year)
number of vacancies             0 / 1                  "0 of 0" / "1 of 1"
number of filters chosen        0 / 1                  every vacancy /
                                                       only the matches

The first two rows use the range checks from the lecture. V4 has no
pay listed, so raising the minimum from £0 to £1 removes it. V1 still
qualifies at £34,000 but drops out at £34,001. The table also covers
low, middle and high values.

Two hourly rates give £30,925.125 a year. Both round up to £30,925.13,
so both pass at that limit and fail 1p above it.

Actual results: 8/8 passed.
"""
import unittest

from jobfinder.search import apply_vacancy_filters

LOCATIONS = ["Leicester", "Nottingham", "London"]
V1 = {"id": "V1", "location": "Leicester", "arrangement": "on-site",
      "contract_type": "permanent", "pay_min": 30000, "pay_max": 34000,
      "pay_unit": "year"}
V2 = {"id": "V2", "location": "Nottingham", "arrangement": "hybrid",
      "contract_type": "fixed-term", "pay_min": 2200, "pay_max": 2400,
      "pay_unit": "month"}
V3 = {"id": "V3", "location": "Leicester", "arrangement": "remote",
      "contract_type": "permanent", "pay_min": 18, "pay_max": 22,
      "pay_unit": "hour", "weekly_hours": 35, "paid_weeks": 52}
V4 = {"id": "V4", "location": "London", "arrangement": "on-site",
      "contract_type": "fixed-term", "pay_min": 0, "pay_max": 0,
      "pay_unit": ""}


def search(location, arrangement, minimum_salary):
    """Return the search message and the IDs of the matching jobs."""
    message, matches = apply_vacancy_filters(
        [V1, V2, V3, V4], LOCATIONS, location, arrangement, "",
        minimum_salary)
    found = []
    for vacancy in matches:
        found.append(vacancy["id"])
    return message, found


class TestApplyVacancyFiltersBVA(unittest.TestCase):

    def test_minimum_salary_of_minus_one_zero_and_one(self):
        self.assertEqual(("Error: the minimum salary cannot be negative",
                          []), search("London", "", -1))
        # With a minimum of 0, V4 still matches despite the missing pay.
        self.assertEqual(("1 of 4 vacancies match", ["V4"]),
                         search("London", "", 0))
        self.assertEqual(("0 of 4 vacancies match", []),
                         search("London", "", 1))

    def test_minimum_salary_range_for_v1(self):
        self.assertEqual(("Error: the minimum salary cannot be negative",
                          []), search("", "on-site", -500))
        self.assertEqual(("1 of 4 vacancies match", ["V1"]),
                         search("", "on-site", 17000))
        self.assertEqual(("1 of 4 vacancies match", ["V1"]),
                         search("", "on-site", 33999))
        self.assertEqual(("1 of 4 vacancies match", ["V1"]),
                         search("", "on-site", 34000))
        self.assertEqual(("0 of 4 vacancies match", []),
                         search("", "on-site", 34001))
        self.assertEqual(("0 of 4 vacancies match", []),
                         search("", "on-site", 60000))

    def test_at_and_one_pound_over_the_top_monthly_pay_for_a_year(self):
        # 2,400 x 12 = 28,800
        self.assertEqual(("1 of 4 vacancies match", ["V2"]),
                         search("", "hybrid", 28800))
        self.assertEqual(("0 of 4 vacancies match", []),
                         search("", "hybrid", 28801))

    def test_at_and_one_pound_over_the_top_hourly_pay_for_a_year(self):
        # 22 x 35 x 52 = 40,040
        self.assertEqual(("1 of 4 vacancies match", ["V3"]),
                         search("", "remote", 40040))
        self.assertEqual(("0 of 4 vacancies match", []),
                         search("", "remote", 40041))

    def test_exactly_the_top_hourly_pay_when_it_has_pence(self):
        # £16.15 for 2,000 hours comes to £32,300. Python gives
        # 32299.999999999996 before rounding, just under the limit.
        hourly = {"id": "V5", "location": "Leicester",
                  "arrangement": "on-site", "contract_type": "permanent",
                  "pay_min": 16.15, "pay_max": 16.15, "pay_unit": "hour",
                  "weekly_hours": 40, "paid_weeks": 50}
        actual = apply_vacancy_filters([hourly], LOCATIONS, "", "", "",
                                       32300)
        self.assertEqual(("1 of 1 vacancies match", [hourly]), actual)

    def test_list_with_no_vacancies_and_with_one(self):
        actual = apply_vacancy_filters([], LOCATIONS, "Leicester", "", "", 0)
        self.assertEqual(("0 of 0 vacancies match", []), actual)
        actual = apply_vacancy_filters([V1], LOCATIONS, "Leicester", "", "",
                                       0)
        self.assertEqual(("1 of 1 vacancies match", [V1]), actual)

    def test_no_filter_chosen_and_one_filter(self):
        self.assertEqual(("No filters chosen, so every vacancy is listed",
                          ["V1", "V2", "V3", "V4"]), search("", "", 0))
        self.assertEqual(("1 of 4 vacancies match", ["V2"]),
                         search("Nottingham", "", 0))

    def test_two_rates_at_the_same_half_penny(self):
        jobs = []
        for rate, weeks in [(16.83, 49), (16.17, 51)]:
            jobs.append({"pay_max": rate, "pay_unit": "hour",
                         "weekly_hours": 37.5, "paid_weeks": weeks})
        self.assertEqual(("2 of 2 vacancies match", jobs),
                         apply_vacancy_filters(jobs, [], "", "", "",
                                               30925.13))
        self.assertEqual(("0 of 2 vacancies match", []),
                         apply_vacancy_filters(jobs, [], "", "", "",
                                               30925.14))


if __name__ == "__main__":
    unittest.main()
