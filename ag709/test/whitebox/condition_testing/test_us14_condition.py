"""US14 white-box tests for assess_work_arrangement.

Technique: Condition Testing
Tools: unittest and coverage.py for the coverage report

Five decisions use 'and'. A dash means an earlier condition was false, so
Python skipped the next check. In test 11 the job is on site. N is false,
so the applicant can leave the region blank. B, D and N keep the same
meaning each time they appear.

Decision 1   A: arrangement == ""
Decision 2   B: arrangement != "remote"     C: the seeker is remote only
Decision 3   N: arrangement != "on-site"    D: len(regions) > 0
             E: the seeker's region is ""
Decision 4   N: arrangement != "on-site"    D: len(regions) > 0
             F: region is not in regions
Decision 5   B: arrangement != "remote"     G: len(sites) == 0
Decision 6   B: arrangement != "remote"     H: first office is not near
Decision 7   I: other_site == ""
Decision 8   J: days needed > days the seeker can do
Decision 9   K: clash != ""
After 9      L: days needed > number of different weekdays listed
In available_weekdays, M is true for a day not yet counted.
The days needed are the number on the advert, or the number of
different required weekdays if that is more.

Test   Conditions
1      A true
2      A false, B true,  C true
3      B true,  C false, N true,  D false, E -, F -, G true
4      B false, C -,     N true,  D true,  E true
5      N true,  D true,  E false, F true
6      N true,  D true,  E false, F false, B false, G -, H -, J false,
       K false
7      B true,  G false, H true,  I true
8      H true,  I false, J true
9      H false, J false, K true
10     J false, K false, M true then false, L true
11     B true,  C false, N false, D -, E -, F -, G false, H false,
       J false, K false, L false
       In test 6, L is false because the role needs no office days.

Test   Expected result
1      Unknown, the advert does not say where the work is done
2      Not practical, the seeker only wants remote work
3      Unknown, no office is listed
4      Unknown, the seeker has to add a region
5      Not practical, remote work is only for the North West
6      Practical
7      Not practical, no office can be reached
8      Not practical, 3 days are needed and the seeker can do 1
9      Not practical, the seeker is not free on Thursday
10     Not practical, Monday appears twice but counts once
11     Practical, the regions do not apply to an on-site role, so the
       seeker's region is not needed

Actual results: 11/11 passed.
"""
import unittest

from jobfinder.search import assess_work_arrangement


def vacancy(arrangement, regions, sites, days, weekdays):
    return {"arrangement": arrangement, "remote_regions": regions,
            "sites": sites, "onsite_days": days,
            "required_weekdays": weekdays}


def seeker(remote_only, region, locations, days, weekdays):
    return {"remote_only": remote_only, "region": region,
            "locations": locations, "onsite_days": days,
            "weekdays": weekdays}


class TestAssessWorkArrangementCondition(unittest.TestCase):

    def test_1_arrangement_blank(self):
        answer = assess_work_arrangement(
            vacancy("", [], ["Manchester"], 3, []),
            seeker(False, "North West", ["Manchester"], 3, []))
        self.assertEqual("Unknown: the advert does not say where the work "
                         "is done", answer)

    def test_2_office_role_and_remote_only(self):
        answer = assess_work_arrangement(
            vacancy("hybrid", [], ["Manchester"], 3, []),
            seeker(True, "North West", ["Manchester"], 3, []))
        self.assertEqual("Not practical: this role has office days but you "
                         "only want remote work", answer)

    def test_3_office_role_without_regions_or_offices(self):
        answer = assess_work_arrangement(
            vacancy("hybrid", [], [], 3, []),
            seeker(False, "North West", ["Manchester"], 3, []))
        self.assertEqual("Unknown: the advert does not list an office",
                         answer)

    def test_4_remote_role_and_region_blank(self):
        answer = assess_work_arrangement(
            vacancy("remote", ["North West"], [], 0, []),
            seeker(True, "", [], 0, []))
        self.assertEqual("Unknown: remote work is limited to certain "
                         "regions, so add your region to check", answer)

    def test_5_region_not_in_the_regions(self):
        answer = assess_work_arrangement(
            vacancy("remote", ["North West"], [], 0, []),
            seeker(True, "Yorkshire", [], 0, []))
        self.assertEqual("Not practical: remote work is only open to "
                         "people in North West", answer)

    def test_6_remote_role_and_region_in_the_regions(self):
        answer = assess_work_arrangement(
            vacancy("remote", ["North West"], [], 0, []),
            seeker(True, "North West", [], 0, []))
        self.assertEqual("Practical", answer)

    def test_7_no_office_near(self):
        answer = assess_work_arrangement(
            vacancy("hybrid", [], ["Manchester", "Liverpool"], 3, []),
            seeker(False, "North West", ["Preston"], 3, []))
        self.assertEqual("Not practical: none of the offices is somewhere "
                         "you can travel to", answer)

    def test_8_second_office_near_but_too_many_days(self):
        answer = assess_work_arrangement(
            vacancy("hybrid", [], ["Manchester", "Liverpool"], 3, []),
            seeker(False, "North West", ["Liverpool"], 1, []))
        self.assertEqual("Not practical: 3 days a week on site are needed "
                         "but you can do 1", answer)

    def test_9_first_office_near_but_busy_on_a_required_day(self):
        # Tuesday works. Thursday is the first clash.
        answer = assess_work_arrangement(
            vacancy("hybrid", [], ["Manchester"], 3,
                    ["Tuesday", "Thursday"]),
            seeker(False, "North West", ["Manchester"], 3,
                   ["Monday", "Tuesday"]))
        self.assertEqual("Not practical: you must be on site on Thursday "
                         "but you are not free that day", answer)

    def test_10_day_repeated_with_different_capitals(self):
        answer = assess_work_arrangement(
            vacancy("hybrid", [], ["Manchester"], 2, ["Monday"]),
            seeker(False, "North West", ["Manchester"], 2,
                   ["Monday", "MONDAY"]))
        self.assertEqual("Not practical: you have not listed enough "
                         "different weekdays", answer)

    def test_11_on_site_role_with_regions(self):
        answer = assess_work_arrangement(
            vacancy("on-site", ["North West"], ["Manchester"], 2, []),
            seeker(False, "", ["Manchester"], 2, ["Monday", "Tuesday"]))
        self.assertEqual("Practical", answer)


if __name__ == "__main__":
    unittest.main()
