"""US14 black-box tests for assess_work_arrangement.

Technique: Boundary Value Analysis
Tools: unittest and coverage.py

The starting point is the hybrid role from equivalence partitioning.
It requires 2 days a week at the Leicester office, including Tuesday.
The seeker can travel to Leicester and work on site for 3 days.
Their free days are Monday, Tuesday and Thursday.

Boundary                          Values tested   Expected
days on site needed (the seeker   0 / 1 / 2 /     Practical for 0 to 3,
can do 3, or 0 when 0 are         3 / 4 / 5       Not practical for 4
needed)                                           and 5
number of offices listed          0 / 1 / 2       Unknown / Practical /
(with 2 only the second one                       Practical with a note
can be reached)
number of remote regions          0 / 1           Practical / Unknown
(seeker's region not given)
number of required days           0 / 1           Practical /
(free on Monday, one day on site)                 Not practical
different days the seeker lists   0 / 1 / 2       Not practical /
(one day needed, no fixed day)                    Practical / Practical

Each test checks one row. The first follows the range example from the
lecture. The seeker can do up to 3 days on site. The lowest possible
number of office days is 0. The two values inside the limits are 1 and
2, with 2 as the middle case. A fourth day takes the job over the
limit. The high case is 5 days.

Test 1 already covers a job with one office. The last test checks
whether the seeker has actually listed enough free weekdays.

Actual results: 5/5 passed.
"""
import unittest

from jobfinder.search import assess_work_arrangement


def make_vacancy():
    return {"arrangement": "hybrid", "sites": ["Leicester"],
            "remote_regions": [], "onsite_days": 2,
            "required_weekdays": ["Tuesday"]}


def make_seeker():
    return {"remote_only": False, "region": "East Midlands",
            "locations": ["Leicester"], "onsite_days": 3,
            "weekdays": ["Monday", "Tuesday", "Thursday"]}


def check_days(needed, can_do):
    vacancy = make_vacancy()
    vacancy["onsite_days"] = needed
    if needed == 0:
        vacancy["required_weekdays"] = []
    seeker = make_seeker()
    seeker["onsite_days"] = can_do
    return assess_work_arrangement(vacancy, seeker)


class TestAssessWorkArrangementBVA(unittest.TestCase):

    def test_days_on_site_from_0_to_5(self):
        self.assertEqual("Practical", check_days(0, 0))
        self.assertEqual("Practical", check_days(1, 3))
        self.assertEqual("Practical", check_days(2, 3))
        self.assertEqual("Practical", check_days(3, 3))
        self.assertEqual("Not practical: 4 days a week on site are needed "
                         "but you can do 3", check_days(4, 3))
        self.assertEqual("Not practical: 5 days a week on site are needed "
                         "but you can do 3", check_days(5, 3))

    def test_no_office_and_two_offices(self):
        vacancy = make_vacancy()
        vacancy["sites"] = []
        self.assertEqual("Unknown: the advert does not list an office",
                         assess_work_arrangement(vacancy, make_seeker()))
        # The seeker can get to Leicester but not Derby.
        vacancy = make_vacancy()
        vacancy["sites"] = ["Derby", "Leicester"]
        self.assertEqual("Practical (at the Leicester office, because "
                         "Derby is too far)",
                         assess_work_arrangement(vacancy, make_seeker()))

    def test_no_remote_region_and_one(self):
        # A blank region only matters if the job limits remote work by region.
        seeker = make_seeker()
        seeker["region"] = ""
        self.assertEqual("Practical",
                         assess_work_arrangement(make_vacancy(), seeker))
        vacancy = make_vacancy()
        vacancy["remote_regions"] = ["East Midlands"]
        self.assertEqual("Unknown: remote work is limited to certain "
                         "regions, so add your region to check",
                         assess_work_arrangement(vacancy, seeker))

    def test_no_required_day_and_one(self):
        seeker = make_seeker()
        seeker["weekdays"] = ["Monday"]
        seeker["onsite_days"] = 1
        vacancy = make_vacancy()
        vacancy["onsite_days"] = 1
        vacancy["required_weekdays"] = []
        self.assertEqual("Practical",
                         assess_work_arrangement(vacancy, seeker))
        vacancy["required_weekdays"] = ["Tuesday"]
        self.assertEqual("Not practical: you must be on site on Tuesday "
                         "but you are not free that day",
                         assess_work_arrangement(vacancy, seeker))

    def test_zero_one_and_two_free_weekdays(self):
        vacancy = make_vacancy()
        vacancy["onsite_days"] = 1
        vacancy["required_weekdays"] = []
        seeker = make_seeker()
        seeker["weekdays"] = []
        self.assertEqual("Not practical: you have not listed enough "
                         "different weekdays",
                         assess_work_arrangement(vacancy, seeker))
        seeker["weekdays"] = ["Tuesday"]
        self.assertEqual("Practical",
                         assess_work_arrangement(vacancy, seeker))
        seeker["weekdays"] = ["Monday", "Tuesday"]
        self.assertEqual("Practical",
                         assess_work_arrangement(vacancy, seeker))


if __name__ == "__main__":
    unittest.main()
