"""US14 black-box tests for assess_work_arrangement.

Technique: Category Partition Method
Tools: TSLGenerator for the frames, unittest for the tests

TSLgenerator-linux us14_categories.txt -o us14_frames.tsl

Each of the 12 frames has a test with the same number.

The default role requires 5 days a week on site in Nottingham or
Derby, including Monday and Friday. The seeker lives in the East
Midlands, can travel to Nottingham and is free Monday to Friday.

Each <single> frame checks one choice. Hybrid and on-site jobs share a
choice. Frames 3 to 5 use a hybrid job because the region matters
for remote work. The advert allows the East Midlands. The seeker gives
that region in frame 3, leaves it blank in frame 4 and gives Yorkshire
in frame 5. Frame 10 uses a remote job.

Frame        Expected result
1            Unknown, the advert does not say where the work is done
2            Not practical, the seeker only wants remote work
3            Practical
4            Unknown, the seeker has to add a region
5            Not practical, remote work is only for the East Midlands
6            Unknown, no office is listed
7            Not practical, no office can be reached
8            Not practical, 5 days are needed and the seeker can do 3
9            Not practical, the seeker is not free on Friday
10 and 11    Practical
12           Practical, with a note that it is at the Derby office

Actual results: 12/12 passed.
"""
import unittest

from jobfinder.search import assess_work_arrangement


def make_vacancy():
    return {"arrangement": "on-site", "sites": ["Nottingham", "Derby"],
            "remote_regions": [], "onsite_days": 5,
            "required_weekdays": ["Monday", "Friday"]}


def make_seeker():
    return {"remote_only": False, "region": "East Midlands",
            "locations": ["Nottingham"], "onsite_days": 5,
            "weekdays": ["Monday", "Tuesday", "Wednesday", "Thursday",
                         "Friday"]}


class TestAssessWorkArrangementCategoryPartition(unittest.TestCase):

    def test_frame_1_arrangement_not_given(self):
        # Test Case 1 <single>  Arrangement: not given
        vacancy = make_vacancy()
        vacancy["arrangement"] = ""
        self.assertEqual("Unknown: the advert does not say where the work "
                         "is done",
                         assess_work_arrangement(vacancy, make_seeker()))

    def test_frame_2_remote_only(self):
        # Test Case 2 <single>  Remote only: yes
        seeker = make_seeker()
        seeker["remote_only"] = True
        self.assertEqual("Not practical: this role has office days but you "
                         "only want remote work",
                         assess_work_arrangement(make_vacancy(), seeker))

    def test_frame_3_region_is_listed(self):
        # Test Case 3 <single>  Remote regions: seeker's region is listed
        vacancy = make_vacancy()
        vacancy["arrangement"] = "hybrid"
        vacancy["remote_regions"] = ["East Midlands"]
        self.assertEqual("Practical",
                         assess_work_arrangement(vacancy, make_seeker()))

    def test_frame_4_region_not_given(self):
        # Test Case 4 <single>  Remote regions: seeker's region not given
        vacancy = make_vacancy()
        vacancy["arrangement"] = "hybrid"
        vacancy["remote_regions"] = ["East Midlands"]
        seeker = make_seeker()
        seeker["region"] = ""
        self.assertEqual("Unknown: remote work is limited to certain "
                         "regions, so add your region to check",
                         assess_work_arrangement(vacancy, seeker))

    def test_frame_5_region_not_listed(self):
        # Test Case 5 <single>  Remote regions: seeker's region not listed
        vacancy = make_vacancy()
        vacancy["arrangement"] = "hybrid"
        vacancy["remote_regions"] = ["East Midlands"]
        seeker = make_seeker()
        seeker["region"] = "Yorkshire"
        self.assertEqual("Not practical: remote work is only open to "
                         "people in East Midlands",
                         assess_work_arrangement(vacancy, seeker))

    def test_frame_6_no_office_listed(self):
        # Test Case 6 <single>  Offices: none listed
        vacancy = make_vacancy()
        vacancy["sites"] = []
        self.assertEqual("Unknown: the advert does not list an office",
                         assess_work_arrangement(vacancy, make_seeker()))

    def test_frame_7_no_office_can_be_reached(self):
        # Test Case 7 <single>  Offices: none can be reached
        seeker = make_seeker()
        seeker["locations"] = ["Lincoln"]
        self.assertEqual("Not practical: none of the offices is somewhere "
                         "you can travel to",
                         assess_work_arrangement(make_vacancy(), seeker))

    def test_frame_8_more_days_than_the_seeker_can_do(self):
        # Test Case 8 <single>  Days on site: more than the seeker can do
        seeker = make_seeker()
        seeker["onsite_days"] = 3
        self.assertEqual("Not practical: 5 days a week on site are needed "
                         "but you can do 3",
                         assess_work_arrangement(make_vacancy(), seeker))

    def test_frame_9_not_free_on_a_required_day(self):
        # Test Case 9 <single>  Required weekdays: seeker is not free on one
        seeker = make_seeker()
        seeker["weekdays"] = ["Monday", "Tuesday", "Wednesday", "Thursday"]
        self.assertEqual("Not practical: you must be on site on Friday but "
                         "you are not free that day",
                         assess_work_arrangement(make_vacancy(), seeker))

    def test_frame_10_remote_role(self):
        # Test Case 10 (Key = 2.1.1.1.1.1.)
        vacancy = {"arrangement": "remote", "sites": [],
                   "remote_regions": [], "onsite_days": 0,
                   "required_weekdays": []}
        self.assertEqual("Practical",
                         assess_work_arrangement(vacancy, make_seeker()))

    def test_frame_11_first_office_can_be_reached(self):
        # Test Case 11 (Key = 3.1.1.2.1.1.)
        self.assertEqual("Practical",
                         assess_work_arrangement(make_vacancy(),
                                                 make_seeker()))

    def test_frame_12_only_another_office_can_be_reached(self):
        # Test Case 12 (Key = 3.1.1.3.1.1.)
        seeker = make_seeker()
        seeker["locations"] = ["Derby"]
        self.assertEqual("Practical (at the Derby office, because "
                         "Nottingham is too far)",
                         assess_work_arrangement(make_vacancy(), seeker))


if __name__ == "__main__":
    unittest.main()
