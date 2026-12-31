"""US13 white-box tests for apply_vacancy_filters (research component).

Technique: Concolic Testing
Tool: unittest runs one test per row. See __init__.py for the method.

L, A and C are the location, work arrangement and contract filters.
The advert uses l, a and c, with l = "" for a missing location.
The search ignores case when it checks L against the list of known
locations K and when it compares L with l.

K = [Leicester, Nottingham]. V1 is a permanent hybrid job in
Leicester. It pays £30,000 to £34,000 a year. H is the top of the
annual range rounded to the nearest penny, so H = 34000.

Run 1 uses all four filters. Run 2 raises the minimum salary S from
£30,000 to £40,000. That puts V1 below the minimum. The symbolic
tests also try leaving individual filters blank.

"..." stands for the checks this run shares with run 1.

Run  Input                       Path condition seen         Negated next
1    L = Leicester, A = hybrid,  a filter is chosen, L in    H >= S
     C = permanent, S = 30000,   K, A valid, C valid,
     list = [V1]                 S >= 0, list not empty,
                                 l = L, a = A, c = C,
                                 S != 0, pay shown, H >= S
2    run 1 with S = 40000        ..., H < S                  pay shown
3    run 1 with no pay on V1     ..., pay not shown          S != 0
4    run 1 with S = 0            ..., c = C, S = 0           c = C
5    run 1 with C = fixed-term   ..., a = A, c != C          a = A
6    run 1 with A = remote       ..., l = L, a != A          l = L
7    run 1 with L = Nottingham   ..., l != L                 list not empty
8    run 1 with an empty list    ..., the loop is not        S >= 0
                                 entered
9    run 1 with S = -1           ..., C valid, S < 0         C valid
10   run 1 with C = casual       ..., A valid, C not valid   A valid
11   run 1 with A = office       ..., L in K, A not valid    L in K
12   run 1 with L = Derby        a filter is chosen,         a filter is
                                 L not in K                  chosen
13   no filters, list = [V1]     L, A, C = "" and S = 0      (nothing left)

Expected results by run
  runs 1 and 4        V1 is listed, "1 of 1 vacancies match"
  runs 2, 3, 5, 6, 7  V1 is left out, "0 of 1 vacancies match"
  run 8               "0 of 0 vacancies match"
  runs 9 to 12        an error message and an empty list
  run 13              every vacancy is listed

Actual results: 13/13 passed.
"""
import unittest

from jobfinder.search import apply_vacancy_filters

K = ["Leicester", "Nottingham"]
V1 = {"id": "V1", "location": "Leicester", "arrangement": "hybrid",
      "contract_type": "permanent", "pay_min": 30000, "pay_max": 34000,
      "pay_unit": "year"}
LISTED = ("1 of 1 vacancies match", [V1])
LEFT_OUT = ("0 of 1 vacancies match", [])


def run(location, arrangement, contract_type, minimum_salary):
    """Check the filters against just V1."""
    return apply_vacancy_filters([V1], K, location, arrangement,
                                 contract_type, minimum_salary)


class TestApplyVacancyFiltersConcolic(unittest.TestCase):

    def test_run_1_first_input(self):
        self.assertEqual(LISTED,
                         run("Leicester", "hybrid", "permanent", 30000))

    def test_run_2_minimum_above_the_top_pay(self):
        self.assertEqual(LEFT_OUT,
                         run("Leicester", "hybrid", "permanent", 40000))

    def test_run_3_pay_not_shown(self):
        no_pay = {"id": "V1", "location": "Leicester",
                  "arrangement": "hybrid", "contract_type": "permanent",
                  "pay_min": 0, "pay_max": 0, "pay_unit": ""}
        actual = apply_vacancy_filters([no_pay], K, "Leicester", "hybrid",
                                       "permanent", 30000)
        self.assertEqual(LEFT_OUT, actual)

    def test_run_4_no_minimum_salary(self):
        self.assertEqual(LISTED, run("Leicester", "hybrid", "permanent", 0))

    def test_run_5_other_contract_type(self):
        self.assertEqual(LEFT_OUT,
                         run("Leicester", "hybrid", "fixed-term", 30000))

    def test_run_6_other_arrangement(self):
        self.assertEqual(LEFT_OUT,
                         run("Leicester", "remote", "permanent", 30000))

    def test_run_7_other_location(self):
        self.assertEqual(LEFT_OUT,
                         run("Nottingham", "hybrid", "permanent", 30000))

    def test_run_8_empty_list(self):
        actual = apply_vacancy_filters([], K, "Leicester", "hybrid",
                                       "permanent", 30000)
        self.assertEqual(("0 of 0 vacancies match", []), actual)

    def test_run_9_negative_salary(self):
        self.assertEqual(("Error: the minimum salary cannot be negative",
                          []),
                         run("Leicester", "hybrid", "permanent", -1))

    def test_run_10_contract_type_not_valid(self):
        self.assertEqual(("Error: 'casual' is not a contract type", []),
                         run("Leicester", "hybrid", "casual", 30000))

    def test_run_11_arrangement_not_valid(self):
        self.assertEqual(("Error: 'office' is not a work arrangement", []),
                         run("Leicester", "office", "permanent", 30000))

    def test_run_12_location_not_known(self):
        self.assertEqual(("Error: 'Derby' is not a known location", []),
                         run("Derby", "hybrid", "permanent", 30000))

    def test_run_13_no_filters(self):
        self.assertEqual(("No filters chosen, so every vacancy is listed",
                          [V1]),
                         run("", "", "", 0))


if __name__ == "__main__":
    unittest.main()
