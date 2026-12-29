"""US12 white-box tests for assess_profile_fit.

Technique: Branch Testing
Tools: unittest and coverage.py with --branch

The numbers match the decisions in search.py. Test 3 checks skills, test
4 qualifications and test 5 jobs. Each runs one loop and skips the other
two.

Test                    Branches taken
1 no criteria           1T
2 empty profile         1F, 2T
3 three skills          2F, skills loop entered, 3T, 3F 4T, 4F,
                        other two loops skipped, 9F
4 six qualifications    skills loop skipped, qualifications loop
                        entered, 5T, 5F 6T, 6F 7T, 7F, and the two
                        checks after 5 true for a course still
                        ongoing and an award after today
5 three jobs            jobs loop entered, 8F, 8T, 9T
6 helper functions      _find_qualification skips a future renewal,
                        keeps the newest award that is still valid and
                        passes over an older valid one and an expired
                        one. Test 4 takes its checks for a missing
                        expiry date both ways. The job check leaves out
                        a job that has not started and counts a current
                        job up to today
7 end of year 9999      _contract_months takes the last date branch and
                        adds a month only for a job starting on the first.
                        Test 5 already takes the ordinary date branch.
Today is 2026-12-14 except in test 7.

Test  Expected result
1     "no essential criteria"
2     "profile empty"
3     assessed: SQL met, Java and Python not met
4     assessed: A-level Maths met, Driving Licence and First Aid at
      Work not met, MSc Computing still ongoing, BSc Maths not yet
      awarded, Food Hygiene incomplete
5     assessed: experience not met (21 months, 36 needed)
6     assessed: First Aid at Work met, experience met (6 months, 6
      needed)
7     assessed: 2 months from 1 November but only 1 from 2 November

Actual results: 7/7 passed.
"""
import unittest

from jobfinder.search import assess_profile_fit

TODAY = "2026-12-14"


def qualification(title, kind, expiry_date):
    return {"title": title, "type": kind, "status": "completed",
            "expiry_date": expiry_date}


class TestAssessProfileFitBranch(unittest.TestCase):

    def test_1_no_criteria(self):
        vacancy = {"essential_skills": [], "essential_qualifications": [],
                   "min_experience_months": 0}
        profile = {"skills": [], "qualifications": [], "jobs": []}
        self.assertEqual(("no essential criteria", [], [], []),
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_2_empty_profile(self):
        vacancy = {"essential_skills": [], "essential_qualifications": [],
                   "min_experience_months": 6}
        profile = {"skills": [], "qualifications": [], "jobs": []}
        self.assertEqual(("profile empty", [], [], []),
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_3_three_skills(self):
        vacancy = {"essential_skills": [{"name": "Java", "level": 2},
                                        {"name": "Python", "level": 4},
                                        {"name": "SQL", "level": 3}],
                   "essential_qualifications": [],
                   "min_experience_months": 0}
        profile = {"skills": [{"name": "Python", "level": 3},
                              {"name": "SQL", "level": 3}],
                   "qualifications": [], "jobs": []}
        expected = ("assessed",
                    ["SQL: level 3", "experience: 0 months (0 needed)"],
                    ["Java: not on your profile",
                     "Python: level 3 but level 4 is needed"],
                    [])
        self.assertEqual(expected,
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_4_six_qualifications(self):
        course = qualification("MSc Computing", "degree", "")
        course["status"] = "ongoing"
        degree = qualification("BSc Maths", "degree", "")
        degree["award_date"] = "2026-12-15"
        vacancy = {"essential_skills": [],
                   "essential_qualifications": ["Driving Licence",
                                                "First Aid at Work",
                                                "Food Hygiene",
                                                "A-level Maths",
                                                "MSc Computing",
                                                "BSc Maths"],
                   "min_experience_months": 0}
        profile = {"skills": [], "jobs": [],
                   "qualifications": [
                       qualification("First Aid at Work", "certificate",
                                     "2025-01-31"),
                       qualification("Food Hygiene", "certificate", ""),
                       qualification("A-level Maths", "school", ""),
                       course, degree]}
        expected = ("assessed",
                    ["A-level Maths", "experience: 0 months (0 needed)"],
                    ["Driving Licence: not on your profile",
                     "First Aid at Work: expired on 2025-01-31",
                     "MSc Computing: course still ongoing",
                     "BSc Maths: not yet awarded"],
                    ["Food Hygiene: expiry date not recorded"])
        self.assertEqual(expected,
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_5_three_jobs(self):
        # Jobs 1 and 2 overlap (8 true). A gap before job 3 makes 8
        # false.
        vacancy = {"essential_skills": [], "essential_qualifications": [],
                   "min_experience_months": 36}
        profile = {"skills": [], "qualifications": [],
                   "jobs": [{"start_date": "2022-01-01",
                             "end_date": "2022-12-31"},
                            {"start_date": "2022-10-01",
                             "end_date": "2023-03-31"},
                            {"start_date": "2024-01-01",
                             "end_date": "2024-06-30"}]}
        self.assertEqual(("assessed", [],
                          ["experience: 21 months (36 needed)"], []),
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_6_branches_in_the_helper_functions(self):
        # Both the 2025 and 2026 certificates are valid. The 2026 renewal
        # comes first, so the older certificate should not replace it.
        newer = qualification("First Aid at Work", "certificate",
                              "2029-03-01")
        newer["award_date"] = "2026-03-01"
        still_valid = qualification("First Aid at Work", "certificate",
                                    "2028-03-01")
        still_valid["award_date"] = "2025-03-01"
        older = qualification("First Aid at Work", "certificate",
                              "2026-03-01")
        older["award_date"] = "2023-03-01"
        future = qualification("First Aid at Work", "certificate", "")
        future["award_date"] = "2027-01-01"
        vacancy = {"essential_skills": [],
                   "essential_qualifications": ["First Aid at Work"],
                   "min_experience_months": 6}
        # The job starting in 2027 adds no experience yet.
        profile = {"skills": [],
                   "qualifications": [newer, still_valid, older, future],
                   "jobs": [{"start_date": "2027-01-04", "end_date": ""},
                            {"start_date": "2026-06-01", "end_date": ""}]}
        self.assertEqual(("assessed",
                          ["First Aid at Work",
                           "experience: 6 months (6 needed)"], [], []),
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_7_last_day_with_and_without_a_complete_month(self):
        vacancy = {"min_experience_months": 2}
        job = {"start_date": "9999-11-01", "end_date": "9999-12-31"}
        result = assess_profile_fit(vacancy, {"jobs": [job]}, "9999-12-31")
        self.assertEqual(["experience: 2 months (2 needed)"], result[1])
        job["start_date"] = "9999-11-02"
        result = assess_profile_fit(vacancy, {"jobs": [job]}, "9999-12-31")
        self.assertEqual(["experience: 1 months (2 needed)"], result[2])


if __name__ == "__main__":
    unittest.main()
