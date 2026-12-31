"""US13 white-box tests for apply_vacancy_filters (research component).

Technique: Symbolic Execution
Tool: unittest checks the examples for the path conditions below.

Symbols
  L, A, C = the location, arrangement and contract filters
  S = the minimum salary, K = the known locations
  l, a, c = the location, arrangement and contract of a vacancy
            (l is "" if the vacancy has no location)
  H = the highest advertised annual pay from yearly_pay_range,
      rounded to the nearest penny. H has no value if the pay
      cannot be worked out.
P6 skips the loop with an empty list. One job is enough for each
of the other cases because every job goes through the same checks.
A blank filter accepts any value. For example, "l passes L" means
L = "" or l = L. Checks against l and K both ignore case.

Path  Path condition                              Expected result
P1    L, A and C are all "" and S = 0             every vacancy listed
P2    not P1, L != "" and L not in K              Error: location
P3    L is valid, A is not "" or an arrangement   Error: arrangement
P4    L and A valid, C is not "" or a contract    Error: contract type
P5    L, A and C valid, S < 0                     Error: negative salary
      (P6 to P13 all start with not P1, L, A and C valid, S >= 0)
P6    the list is empty                           0 of 0 match
P7    l does not pass L                           left out
P8    l passes L, a does not pass A               left out
P9    l passes L, a passes A, c does not pass C   left out
      (P10 to P13 all have l, a and c passing their filters)
P10   S = 0                                       listed
P11   S > 0, H has no value                       left out
P12   S > 0, H < S                                left out
P13   S > 0, H >= S                               listed

K = [Leicester, Nottingham]. V1 is a permanent hybrid job in
Leicester paying £30,000 to £34,000 a year. P12 asks for £40,000.
Even the top of the range is too low (H = 34000, S = 40000).

Actual results: 13/13 passed.
"""
import unittest

from jobfinder.search import apply_vacancy_filters

K = ["Leicester", "Nottingham"]
V1 = {"id": "V1", "location": "Leicester", "arrangement": "hybrid",
      "contract_type": "permanent", "pay_min": 30000, "pay_max": 34000,
      "pay_unit": "year"}
NO_PAY = {"id": "V2", "location": "Leicester", "arrangement": "hybrid",
          "contract_type": "permanent", "pay_min": 0, "pay_max": 0,
          "pay_unit": ""}
LISTED = ("1 of 1 vacancies match", [V1])
LEFT_OUT = ("0 of 1 vacancies match", [])


def run_path(location, arrangement, contract_type, minimum_salary):
    """Check the filters against just V1."""
    return apply_vacancy_filters([V1], K, location, arrangement,
                                 contract_type, minimum_salary)


class TestApplyVacancyFiltersSymbolic(unittest.TestCase):

    def test_p1_no_filters(self):
        self.assertEqual(("No filters chosen, so every vacancy is listed",
                          [V1]),
                         run_path("", "", "", 0))

    def test_p2_location_not_known(self):
        # L = Derby, which is not in K
        self.assertEqual(("Error: 'Derby' is not a known location", []),
                         run_path("Derby", "", "", 0))

    def test_p3_arrangement_not_valid(self):
        self.assertEqual(("Error: 'office' is not a work arrangement", []),
                         run_path("Leicester", "office", "", 0))

    def test_p4_contract_type_not_valid(self):
        self.assertEqual(("Error: 'casual' is not a contract type", []),
                         run_path("Leicester", "hybrid", "casual", 0))

    def test_p5_negative_salary(self):
        self.assertEqual(("Error: the minimum salary cannot be negative",
                          []),
                         run_path("Leicester", "hybrid", "permanent", -1))

    def test_p6_empty_list(self):
        self.assertEqual(("0 of 0 vacancies match", []),
                         apply_vacancy_filters([], K, "Leicester", "", "",
                                               0))

    def test_p7_location_does_not_pass(self):
        # l = Leicester, L = Nottingham
        self.assertEqual(LEFT_OUT, run_path("Nottingham", "", "", 0))

    def test_p8_arrangement_does_not_pass(self):
        # L = "" so l passes, a = hybrid, A = remote
        self.assertEqual(LEFT_OUT, run_path("", "remote", "", 0))

    def test_p9_contract_does_not_pass(self):
        # l = L, A = "" so a passes, c = permanent, C = fixed-term
        self.assertEqual(LEFT_OUT,
                         run_path("Leicester", "", "fixed-term", 0))

    def test_p10_no_salary_filter(self):
        # l = L, A and C are "" so a and c pass, S = 0
        self.assertEqual(LISTED, run_path("Leicester", "", "", 0))

    def test_p11_pay_not_shown(self):
        # S = 30000 and the advert has no pay figures
        actual = apply_vacancy_filters([NO_PAY], K, "Leicester", "hybrid",
                                       "permanent", 30000)
        self.assertEqual(LEFT_OUT, actual)

    def test_p12_top_pay_below_the_minimum(self):
        # H = 34000, S = 40000
        self.assertEqual(LEFT_OUT,
                         run_path("Leicester", "hybrid", "permanent", 40000))

    def test_p13_top_pay_reaches_the_minimum(self):
        # L = "" so l passes, a = A, c = C, H = 34000, S = 30000
        self.assertEqual(LISTED,
                         run_path("", "hybrid", "permanent", 30000))


if __name__ == "__main__":
    unittest.main()
