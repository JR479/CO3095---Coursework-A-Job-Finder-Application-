"""US14 black-box tests for assess_work_arrangement.

Technique: Equivalence Partitioning
Tools: unittest and coverage.py

Each class starts with the same hybrid job and availability. Each test
changes just the details it needs.
  vacancy  hybrid, office in Leicester, 2 days a week on site,
           Tuesday is a required day, no remote regions
  seeker   does not only want remote work, lives in the East
           Midlands, can travel to Leicester, can do 3 days on site,
           free on Monday, Tuesday and Thursday

Class  Input                                      Expected result
EC1    arrangement not given                      Unknown
EC2    office role (hybrid) that fits             Practical
EC3    remote role, seeker only wants remote      Practical
EC4    office role, seeker only wants remote      Not practical
EC5    remote regions listed, seeker's region     Unknown
       not given
EC6    seeker's region is one of the regions      Practical
EC7    seeker's region is not one of the regions  Not practical
EC8    office role with no office listed          Unknown
EC9    only the second office can be reached      Practical, with a note
EC10   no office can be reached                   Not practical
EC11   more days on site than the seeker can do   Not practical
EC12   required day when the seeker is not free   Not practical
EC13   day and place typed without capitals       Practical
EC14   on-site role that lists remote regions     Practical
       (they do not apply, as it has no remote
       work)
EC15   more required days than the seeker can do,  Not practical
       although the advert asks for fewer days
EC16   Monday and monday required for a one-day    Practical
       role, seeker free on Monday only

EC2 and EC13 use the same office job with lower-case place and day
names. EC3 and EC6 share a remote job that lists the seeker's region
and suits someone who only wants remote work. Both examples should
give "Practical". The other classes have separate tests.

Actual results: 14/14 passed.
"""
import unittest

from jobfinder.search import assess_work_arrangement


def make_vacancy():
    return {"arrangement": "hybrid", "sites": ["Leicester"],
            "remote_regions": [], "onsite_days": 2,
            "required_weekdays": ["Tuesday"]}


def make_remote_vacancy(regions):
    return {"arrangement": "remote", "sites": [],
            "remote_regions": regions, "onsite_days": 0,
            "required_weekdays": []}


def make_seeker():
    return {"remote_only": False, "region": "East Midlands",
            "locations": ["Leicester"], "onsite_days": 3,
            "weekdays": ["Monday", "Tuesday", "Thursday"]}


class TestAssessWorkArrangementEP(unittest.TestCase):

    def test_ec1_arrangement_not_given(self):
        vacancy = make_vacancy()
        vacancy["arrangement"] = ""
        self.assertEqual("Unknown: the advert does not say where the work "
                         "is done",
                         assess_work_arrangement(vacancy, make_seeker()))

    def test_ec2_ec13_office_role_that_fits_without_capitals(self):
        # Case should not matter for "tuesday" or "leicester".
        seeker = make_seeker()
        seeker["locations"] = ["leicester"]
        seeker["weekdays"] = ["monday", "tuesday"]
        self.assertEqual("Practical",
                         assess_work_arrangement(make_vacancy(), seeker))

    def test_ec3_ec6_remote_role_in_the_seekers_region(self):
        vacancy = make_remote_vacancy(["East Midlands", "West Midlands"])
        seeker = make_seeker()
        seeker["remote_only"] = True
        self.assertEqual("Practical",
                         assess_work_arrangement(vacancy, seeker))

    def test_ec4_office_role_for_remote_only_seeker(self):
        seeker = make_seeker()
        seeker["remote_only"] = True
        self.assertEqual("Not practical: this role has office days but you "
                         "only want remote work",
                         assess_work_arrangement(make_vacancy(), seeker))

    def test_ec5_region_not_given(self):
        vacancy = make_remote_vacancy(["East Midlands", "West Midlands"])
        seeker = make_seeker()
        seeker["region"] = ""
        self.assertEqual("Unknown: remote work is limited to certain "
                         "regions, so add your region to check",
                         assess_work_arrangement(vacancy, seeker))

    def test_ec7_region_is_not_listed(self):
        vacancy = make_remote_vacancy(["East Midlands", "West Midlands"])
        seeker = make_seeker()
        seeker["region"] = "Scotland"
        self.assertEqual("Not practical: remote work is only open to "
                         "people in East Midlands, West Midlands",
                         assess_work_arrangement(vacancy, seeker))

    def test_ec8_no_office_listed(self):
        vacancy = make_vacancy()
        vacancy["sites"] = []
        self.assertEqual("Unknown: the advert does not list an office",
                         assess_work_arrangement(vacancy, make_seeker()))

    def test_ec9_only_the_second_office_can_be_reached(self):
        vacancy = make_vacancy()
        vacancy["sites"] = ["Nottingham", "Leicester"]
        self.assertEqual("Practical (at the Leicester office, because "
                         "Nottingham is too far)",
                         assess_work_arrangement(vacancy, make_seeker()))

    def test_ec10_no_office_can_be_reached(self):
        vacancy = make_vacancy()
        vacancy["sites"] = ["Nottingham", "Derby"]
        self.assertEqual("Not practical: none of the offices is somewhere "
                         "you can travel to",
                         assess_work_arrangement(vacancy, make_seeker()))

    def test_ec11_too_many_days_on_site(self):
        vacancy = make_vacancy()
        vacancy["onsite_days"] = 5
        self.assertEqual("Not practical: 5 days a week on site are needed "
                         "but you can do 3",
                         assess_work_arrangement(vacancy, make_seeker()))

    def test_ec12_required_day_not_free(self):
        vacancy = make_vacancy()
        vacancy["required_weekdays"] = ["Tuesday", "Friday"]
        self.assertEqual("Not practical: you must be on site on Friday but "
                         "you are not free that day",
                         assess_work_arrangement(vacancy, make_seeker()))

    def test_ec14_on_site_role_that_lists_regions(self):
        vacancy = make_vacancy()
        vacancy["arrangement"] = "on-site"
        vacancy["remote_regions"] = ["Scotland"]
        self.assertEqual("Practical",
                         assess_work_arrangement(vacancy, make_seeker()))

    def test_ec15_more_required_days_than_the_seeker_can_do(self):
        # All three days are free, but the limit is two days on site.
        vacancy = make_vacancy()
        vacancy["required_weekdays"] = ["Monday", "Tuesday", "Thursday"]
        seeker = make_seeker()
        seeker["onsite_days"] = 2
        self.assertEqual("Not practical: 3 days a week on site are needed "
                         "but you can do 2",
                         assess_work_arrangement(vacancy, seeker))

    def test_ec16_same_required_day_listed_twice(self):
        vacancy = make_vacancy()
        vacancy["onsite_days"] = 1
        vacancy["required_weekdays"] = ["Monday", "monday"]
        seeker = make_seeker()
        seeker["onsite_days"] = 1
        seeker["weekdays"] = ["Monday"]
        self.assertEqual("Practical",
                         assess_work_arrangement(vacancy, seeker))


if __name__ == "__main__":
    unittest.main()
