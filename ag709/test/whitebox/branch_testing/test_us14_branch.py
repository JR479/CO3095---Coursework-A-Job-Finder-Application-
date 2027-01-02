"""US14 white-box tests for assess_work_arrangement.

Technique: Branch Testing
Tools: unittest and coverage.py with --branch

Most true branches in search.py end the check. Decision 6 is different.
If the first office is too far away, the function tries the others. Test
6 finds none within reach. Test 7 finds Cardiff, then checks how many
days the job needs.

Test 10 gets past decision 9. Four entries for Monday still leave the
applicant three days short.

Test                          Branches taken
1 arrangement not given       1T
2 remote only seeker          1F, 2T
3 region not given            2F, 3T
4 region not listed           3F, 4T
5 no office listed            4F, 5T
6 no office near              5F, 6T, 7T
7 too many days               6T, 7F, 8T
8 busy on a required day      6F, 8F, 9T
9 everything fits             9F, too few distinct days F
10 Monday four times          9F, too few distinct days T

Test  Expected result
1     Unknown, the advert does not say where the work is done
2     Not practical, the seeker only wants remote work
3     Unknown, the seeker has to add a region
4     Not practical, remote work is only for Wales and Scotland
5     Unknown, no office is listed
6     Not practical, no office can be reached
7     Not practical, 5 days are needed and the seeker can do 3
8     Not practical, the seeker is not free on Monday
9     Practical
10    Not practical, only one different day for a four-day role

Actual results: 10/10 passed.
"""
import unittest

from jobfinder.search import assess_work_arrangement

WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]


def vacancy(arrangement, regions, sites, days, weekdays):
    return {"arrangement": arrangement, "remote_regions": regions,
            "sites": sites, "onsite_days": days,
            "required_weekdays": weekdays}


def seeker(remote_only, region, locations, days, weekdays):
    return {"remote_only": remote_only, "region": region,
            "locations": locations, "onsite_days": days,
            "weekdays": weekdays}


class TestAssessWorkArrangementBranch(unittest.TestCase):

    def test_1_arrangement_not_given(self):
        answer = assess_work_arrangement(
            vacancy("", [], [], 0, []),
            seeker(False, "Wales", ["Cardiff"], 5, WEEK))
        self.assertEqual("Unknown: the advert does not say where the work "
                         "is done", answer)

    def test_2_remote_only_seeker(self):
        answer = assess_work_arrangement(
            vacancy("on-site", [], ["Cardiff"], 5, WEEK),
            seeker(True, "Wales", ["Cardiff"], 5, WEEK))
        self.assertEqual("Not practical: this role has office days but you "
                         "only want remote work", answer)

    def test_3_region_not_given(self):
        answer = assess_work_arrangement(
            vacancy("remote", ["Wales", "Scotland"], [], 0, []),
            seeker(True, "", [], 0, []))
        self.assertEqual("Unknown: remote work is limited to certain "
                         "regions, so add your region to check", answer)

    def test_4_region_not_listed(self):
        answer = assess_work_arrangement(
            vacancy("remote", ["Wales", "Scotland"], [], 0, []),
            seeker(True, "London", [], 0, []))
        self.assertEqual("Not practical: remote work is only open to "
                         "people in Wales, Scotland", answer)

    def test_5_no_office_listed(self):
        answer = assess_work_arrangement(
            vacancy("hybrid", ["Wales", "Scotland"], [], 2, []),
            seeker(False, "Wales", ["Cardiff"], 5, WEEK))
        self.assertEqual("Unknown: the advert does not list an office",
                         answer)

    def test_6_no_office_near(self):
        answer = assess_work_arrangement(
            vacancy("on-site", [], ["Swansea", "Newport"], 5, WEEK),
            seeker(False, "Wales", ["Cardiff"], 5, WEEK))
        self.assertEqual("Not practical: none of the offices is somewhere "
                         "you can travel to", answer)

    def test_7_too_many_days(self):
        answer = assess_work_arrangement(
            vacancy("on-site", [], ["Swansea", "Cardiff"], 5, WEEK),
            seeker(False, "Wales", ["Cardiff"], 3, WEEK))
        self.assertEqual("Not practical: 5 days a week on site are needed "
                         "but you can do 3", answer)

    def test_8_busy_on_a_required_day(self):
        answer = assess_work_arrangement(
            vacancy("on-site", [], ["Cardiff"], 5, WEEK),
            seeker(False, "Wales", ["Cardiff"], 5,
                   ["Tuesday", "Wednesday", "Thursday", "Friday"]))
        self.assertEqual("Not practical: you must be on site on Monday but "
                         "you are not free that day", answer)

    def test_9_everything_fits(self):
        answer = assess_work_arrangement(
            vacancy("on-site", [], ["Cardiff"], 5, WEEK),
            seeker(False, "Wales", ["Cardiff"], 5, WEEK))
        self.assertEqual("Practical", answer)

    def test_10_four_mondays_are_one_day(self):
        answer = assess_work_arrangement(
            vacancy("hybrid", [], ["Cardiff"], 4, ["Monday"]),
            seeker(False, "Wales", ["Cardiff"], 4,
                   ["Monday", "Monday", "Monday", "Monday"]))
        self.assertEqual("Not practical: you have not listed enough "
                         "different weekdays", answer)


if __name__ == "__main__":
    unittest.main()
