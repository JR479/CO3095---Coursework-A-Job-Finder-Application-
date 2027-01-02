"""US14 white-box tests for assess_work_arrangement.

Technique: Mutation Testing
Tool: unittest.

The decision numbers refer to jobfinder/search.py.

Mutant  Decision  Operator  Original                Changed to
M1      2         COR       != "remote" and         != "remote" or
                            availability[...]       availability[...]
M2      2         UOI       availability[           not availability[
                            "remote_only"]          "remote_only"]
M3      3         ROR       len(regions) > 0        len(regions) >= 0
M4      6         SVR       sites[0] + " is too     other_site + " is too
                            far)"                   far)"
M5      7         ROR       other_site == ""        other_site != ""
M6      8         ROR       > availability[         >= availability[
                            "onsite_days"]          "onsite_days"]
M7      8         SVR       str(needed)             str(availability[
                                                    "onsite_days"])
M8      5         ROR       len(sites) == 0         len(sites) <= 0
M9      8         ABS       needed > availability[  abs(needed) >
                            "onsite_days"]          availability[
                                                    "onsite_days"]

K marks a test that fails on the mutant.

        T1   T2   T3   T4   T5
M1      K    K    K    K    K
M2      -    K    K    K    K
M3      -    K    -    -    -
M4      -    -    K    -    -
M5      -    -    K    K    -
M6      K    -    -    -    -
M7      -    -    -    -    K
M8      -    -    -    -    -
M9      -    -    -    -    -

M8 is equivalent. A list can't have a negative length, so "<= 0"
and "== 0" both mean the list is empty.

M9 is also equivalent. The function sets needed to whichever is
higher, the advertised days on site or the number of compulsory
weekdays. The latter can't be negative, so neither can needed.
That leaves abs() with nothing to change.

Mutation score = killed / (total - equivalent) = 7 / (9 - 2) = 100%

M1 and M2 give the "remote only" message for jobs the applicant
could consider. M1 fails all five tests and M2 fails four.
The branch_testing tests reach 100% branch coverage but miss M3
and M4. T2 catches M3 by leaving the region blank on an unrestricted
job. T3 catches M4 by checking which office the note says is too far.
AOR was not used because the only + in the function joins text.

Expected results on the real code:
T1  Practical
T2  Practical
T3  Practical (at the Leicester office, because Derby is too far)
T4  Not practical: none of the offices is somewhere you can travel to
T5  Not practical: 4 days a week on site are needed but you can do 2

Actual results: 5/5 passed.
"""
import unittest

from jobfinder.search import assess_work_arrangement


def office_role(sites, days):
    return {"arrangement": "hybrid", "sites": sites, "remote_regions": [],
            "onsite_days": days, "required_weekdays": ["Tuesday"]}


def seeker(remote_only, region, days):
    return {"remote_only": remote_only, "region": region,
            "locations": ["Leicester"], "onsite_days": days,
            "weekdays": ["Tuesday", "Wednesday"]}


class TestAssessWorkArrangementMutation(unittest.TestCase):

    def test_1_remote_role_for_a_remote_only_seeker(self):
        vacancy = {"arrangement": "remote", "sites": [],
                   "remote_regions": [], "onsite_days": 0,
                   "required_weekdays": []}
        self.assertEqual("Practical",
                         assess_work_arrangement(
                             vacancy, seeker(True, "East Midlands", 0)))

    def test_2_no_regions_listed_and_region_not_given(self):
        # The advert allows any region, so the applicant can skip it.
        self.assertEqual("Practical",
                         assess_work_arrangement(
                             office_role(["Leicester"], 2),
                             seeker(False, "", 3)))

    def test_3_second_office_is_the_near_one(self):
        # Check that the note names the two offices in the right order.
        self.assertEqual("Practical (at the Leicester office, because "
                         "Derby is too far)",
                         assess_work_arrangement(
                             office_role(["Derby", "Leicester"], 2),
                             seeker(False, "East Midlands", 3)))

    def test_4_no_office_is_near(self):
        self.assertEqual("Not practical: none of the offices is somewhere "
                         "you can travel to",
                         assess_work_arrangement(
                             office_role(["Derby", "Lincoln"], 2),
                             seeker(False, "East Midlands", 3)))

    def test_5_too_many_days_on_site(self):
        # The message gives the four days needed before the two available.
        self.assertEqual("Not practical: 4 days a week on site are needed "
                         "but you can do 2",
                         assess_work_arrangement(
                             office_role(["Leicester"], 4),
                             seeker(False, "East Midlands", 2)))


if __name__ == "__main__":
    unittest.main()
