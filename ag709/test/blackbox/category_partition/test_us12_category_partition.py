"""US12 black-box tests for assess_profile_fit.

Technique: Category Partition Method
Tools: TSLGenerator for the frames, unittest for the tests

TSLgenerator-linux us12_categories.txt -o us12_frames.tsl

Each of the 11 frames has a test with the same number.

The job asks for SQL at level 3, a First Aid at Work certificate and
12 months of experience. The starting profile meets all three. Each
<single> frame changes one detail. Today is 2026-12-14.

Frame      Expected result
1          "no essential criteria"
2          "profile empty"
3 and 4    assessed, SQL is not met
5 and 6    assessed, First Aid at Work is not met
7          assessed, First Aid at Work is incomplete (no expiry date)
8 and 10   assessed, experience is not met (11 months)
9 and 11   assessed, all three are met

Actual results: 11/11 passed.
"""
import unittest

from jobfinder.search import assess_profile_fit

TODAY = "2026-12-14"
EXPERIENCE_MET = "experience: 12 months (12 needed)"
EXPERIENCE_SHORT = "experience: 11 months (12 needed)"


def make_vacancy():
    return {"essential_skills": [{"name": "SQL", "level": 3}],
            "essential_qualifications": ["First Aid at Work"],
            "min_experience_months": 12}


def make_profile():
    """Build a matching profile with two 6-month jobs."""
    return {"skills": [{"name": "SQL", "level": 4}],
            "qualifications": [{"title": "First Aid at Work",
                                "type": "certificate",
                                "status": "completed",
                                "expiry_date": "2027-06-30"}],
            "jobs": [{"start_date": "2024-01-01", "end_date": "2024-06-30"},
                     {"start_date": "2025-01-01", "end_date": "2025-06-30"}]}


class TestAssessProfileFitCategoryPartition(unittest.TestCase):

    def test_frame_1_no_requirements(self):
        # Test Case 1 <single>  Vacancy requirements: none
        vacancy = {"essential_skills": [], "essential_qualifications": [],
                   "min_experience_months": 0}
        self.assertEqual(("no essential criteria", [], [], []),
                         assess_profile_fit(vacancy, make_profile(), TODAY))

    def test_frame_2_empty_profile(self):
        # Test Case 2 <single>  Profile: empty
        profile = {"skills": [], "qualifications": [], "jobs": []}
        self.assertEqual(("profile empty", [], [], []),
                         assess_profile_fit(make_vacancy(), profile, TODAY))

    def test_frame_3_skill_not_on_profile(self):
        # Test Case 3 <single>  Required skill: not on the profile
        profile = make_profile()
        profile["skills"] = [{"name": "Excel", "level": 4}]
        self.assertEqual(("assessed",
                          ["First Aid at Work", EXPERIENCE_MET],
                          ["SQL: not on your profile"], []),
                         assess_profile_fit(make_vacancy(), profile, TODAY))

    def test_frame_4_skill_level_too_low(self):
        # Test Case 4 <single>  Required skill: level too low
        profile = make_profile()
        profile["skills"] = [{"name": "SQL", "level": 2}]
        self.assertEqual(("assessed",
                          ["First Aid at Work", EXPERIENCE_MET],
                          ["SQL: level 2 but level 3 is needed"], []),
                         assess_profile_fit(make_vacancy(), profile, TODAY))

    def test_frame_5_qualification_not_on_profile(self):
        # Test Case 5 <single>  Required qualification: not on the profile
        profile = make_profile()
        profile["qualifications"] = [{"title": "BSc Computer Science",
                                      "type": "degree",
                                      "status": "completed",
                                      "expiry_date": ""}]
        self.assertEqual(("assessed", ["SQL: level 4", EXPERIENCE_MET],
                          ["First Aid at Work: not on your profile"], []),
                         assess_profile_fit(make_vacancy(), profile, TODAY))

    def test_frame_6_qualification_expired(self):
        # Test Case 6 <single>  Required qualification: expired
        profile = make_profile()
        profile["qualifications"][0]["expiry_date"] = "2026-06-30"
        self.assertEqual(("assessed", ["SQL: level 4", EXPERIENCE_MET],
                          ["First Aid at Work: expired on 2026-06-30"], []),
                         assess_profile_fit(make_vacancy(), profile, TODAY))

    def test_frame_7_expiry_date_not_recorded(self):
        # Test Case 7 <single>  Required qualification: expiry date not
        # recorded
        profile = make_profile()
        profile["qualifications"][0]["expiry_date"] = ""
        self.assertEqual(("assessed", ["SQL: level 4", EXPERIENCE_MET], [],
                          ["First Aid at Work: expiry date not recorded"]),
                         assess_profile_fit(make_vacancy(), profile, TODAY))

    def test_frame_8_separate_jobs_below_minimum(self):
        # Test Case 8 (Key = 2.2.3.4.1.1.)
        profile = make_profile()
        profile["jobs"][1]["end_date"] = "2025-05-31"     # 6 + 5 months
        self.assertEqual(("assessed", ["SQL: level 4", "First Aid at Work"],
                          [EXPERIENCE_SHORT], []),
                         assess_profile_fit(make_vacancy(), profile, TODAY))

    def test_frame_9_separate_jobs_reach_minimum(self):
        # Test Case 9 (Key = 2.2.3.4.1.2.)
        self.assertEqual(("assessed", ["SQL: level 4", "First Aid at Work",
                                       EXPERIENCE_MET], [], []),
                         assess_profile_fit(make_vacancy(), make_profile(),
                                            TODAY))

    def test_frame_10_overlapping_jobs_below_minimum(self):
        # Test Case 10 (Key = 2.2.3.4.2.1.)
        # The overlap counts once, so January to November gives 11 months.
        profile = make_profile()
        profile["jobs"] = [
            {"start_date": "2024-01-01", "end_date": "2024-09-30"},
            {"start_date": "2024-07-01", "end_date": "2024-11-30"}]
        self.assertEqual(("assessed", ["SQL: level 4", "First Aid at Work"],
                          [EXPERIENCE_SHORT], []),
                         assess_profile_fit(make_vacancy(), profile, TODAY))

    def test_frame_11_overlapping_jobs_reach_minimum(self):
        # Test Case 11 (Key = 2.2.3.4.2.2.)
        # Extending the second job to December gives the full 12 months.
        profile = make_profile()
        profile["jobs"] = [
            {"start_date": "2024-01-01", "end_date": "2024-09-30"},
            {"start_date": "2024-07-01", "end_date": "2024-12-31"}]
        self.assertEqual(("assessed", ["SQL: level 4", "First Aid at Work",
                                       EXPERIENCE_MET], [], []),
                         assess_profile_fit(make_vacancy(), profile, TODAY))


if __name__ == "__main__":
    unittest.main()
