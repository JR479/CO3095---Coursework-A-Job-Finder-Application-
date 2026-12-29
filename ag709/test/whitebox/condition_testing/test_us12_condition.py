"""US12 white-box tests for assess_profile_fit.

Technique: Condition Testing
Tools: unittest and coverage.py for the coverage report

Four decisions use 'and'. A dash means Python skipped a check. In test 10
the first job has nothing to overlap. Python skips L, then checks it
twice, once with an overlap and once with a gap.

Decision 1   A: nothing essential listed     B: needed_months == 0
Decision 2   C: the profile lists are all empty
Decision 3   D: skill is None
Decision 4   E: skill["level"] < needed["level"]
Decision 5   F: qualification is None
Decision 6   G: an expiry date is given      H: expiry_date < today
Decision 7   I: type in EXPIRING_TYPES       J: no expiry date is given
Decision 8   K: len(merged) > 0              L: overlaps or next day
Decision 9   M: total_months < needed_months
Helper       N: the title differs            O: status != "completed"
functions    P: found is None                Q: the award is newer
             R: the job starts after today   S: end_date == ""
             T: the skill has the name needed
             U: award_date > today
             V: end == "9999-12-31"          W: start day == 1
             X: no completed award was found
             AA: no expiry date is given     AB: the type expires
             AC: expiry_date < today         AD: valid is None
             AE: newer than the valid award  AF: a valid award was found
After 5      Y: course ongoing               Z: award date after today

Test   Conditions
1      A true,  B true
2      A true,  B false, C false, M false
3      A false, B -,     C true
4      D true, D false, E true, E false, T true, T false
5      F true, X true, AF false
6      F false, X false, Y false, Z false, G true, H true, AA false,
       AC true
7      G true,  H false, I true,  J false, AC false, AD true, AF true
8      G false, H -,     I true,  J true, AA true, AB true
9      G false, H -,     I false, J -, AA true, AB false
10     K false, L -  (first job), K true L true, K true L false, M true
11     N, O, P, Q, R, U, AC, AD and AE true and false, S true, V false,
       W skipped (S is false in 2 and 10)
12     V true, W true then false, M false then true
13     O true (U skipped), then O false with U true. Both give X true
       and F false. Y true (Z skipped), then Y false and Z true.
Today is 2026-12-14 except in test 12.

Test     Expected result
1        "no essential criteria"
2        assessed, experience met (6 months, 6 needed)
3        "profile empty"
4        assessed, Python met, Excel and SQL not met
5        assessed, Forklift Licence not met (not on the profile)
6        assessed, Forklift Licence not met (expired)
7 and 9  assessed, Forklift Licence met
8        assessed, Forklift Licence incomplete (no expiry date)
10       assessed, experience not met (15 months, 24 needed)
11       assessed, Forklift Licence met, experience met (6 months, 6
         needed)
12       assessed, experience met for a 1 June start and below the
         minimum for a 2 June start
13       ongoing course first, then the award is still in the future

Actual results: 13/13 passed.
"""
import unittest

from jobfinder.search import assess_profile_fit

TODAY = "2026-12-14"
NO_EXPERIENCE_NEEDED = "experience: 0 months (0 needed)"


def fit_for_qualification(kind, expiry_date):
    """Check the type and expiry date of a Forklift Licence."""
    vacancy = {"essential_skills": [],
               "essential_qualifications": ["Forklift Licence"],
               "min_experience_months": 0}
    profile = {"skills": [], "jobs": [],
               "qualifications": [{"title": "Forklift Licence",
                                   "type": kind, "status": "completed",
                                   "expiry_date": expiry_date}]}
    return assess_profile_fit(vacancy, profile, TODAY)


def licence(status, award_date, expiry_date):
    return {"title": "Forklift Licence", "type": "licence",
            "status": status, "award_date": award_date,
            "expiry_date": expiry_date}


class TestAssessProfileFitCondition(unittest.TestCase):

    def test_1_nothing_essential_and_no_experience_needed(self):
        vacancy = {"essential_skills": [], "essential_qualifications": [],
                   "min_experience_months": 0}
        profile = {"skills": [], "qualifications": [],
                   "jobs": [{"start_date": "2025-01-01", "end_date": ""}]}
        self.assertEqual(("no essential criteria", [], [], []),
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_2_only_experience_is_needed(self):
        vacancy = {"essential_skills": [], "essential_qualifications": [],
                   "min_experience_months": 6}
        profile = {"skills": [], "qualifications": [],
                   "jobs": [{"start_date": "2025-01-01",
                             "end_date": "2025-06-30"}]}
        self.assertEqual(("assessed", ["experience: 6 months (6 needed)"],
                          [], []),
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_3_empty_profile(self):
        vacancy = {"essential_skills": [],
                   "essential_qualifications": ["Forklift Licence"],
                   "min_experience_months": 0}
        profile = {"skills": [], "qualifications": [], "jobs": []}
        self.assertEqual(("profile empty", [], [], []),
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_4_skill_conditions(self):
        vacancy = {"essential_skills": [{"name": "Excel", "level": 3},
                                        {"name": "SQL", "level": 3},
                                        {"name": "Python", "level": 3}],
                   "essential_qualifications": [],
                   "min_experience_months": 0}
        profile = {"skills": [{"name": "sql", "level": 1},
                              {"name": "python", "level": 5}],
                   "qualifications": [], "jobs": []}
        self.assertEqual(("assessed",
                          ["Python: level 5", NO_EXPERIENCE_NEEDED],
                          ["Excel: not on your profile",
                           "SQL: level 1 but level 3 is needed"], []),
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_5_qualification_missing(self):
        vacancy = {"essential_skills": [],
                   "essential_qualifications": ["Forklift Licence"],
                   "min_experience_months": 0}
        profile = {"skills": [{"name": "SQL", "level": 1}],
                   "qualifications": [], "jobs": []}
        self.assertEqual(("assessed", [NO_EXPERIENCE_NEEDED],
                          ["Forklift Licence: not on your profile"], []),
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_6_expiry_date_given_and_passed(self):
        self.assertEqual(("assessed", [NO_EXPERIENCE_NEEDED],
                          ["Forklift Licence: expired on 2026-12-01"], []),
                         fit_for_qualification("licence", "2026-12-01"))

    def test_7_expiry_date_given_and_not_passed(self):
        self.assertEqual(("assessed", ["Forklift Licence",
                                       NO_EXPERIENCE_NEEDED], [], []),
                         fit_for_qualification("licence", "2027-12-01"))

    def test_8_no_expiry_date_on_a_licence(self):
        self.assertEqual(("assessed", [NO_EXPERIENCE_NEEDED], [],
                          ["Forklift Licence: expiry date not recorded"]),
                         fit_for_qualification("licence", ""))

    def test_9_no_expiry_date_on_a_type_that_does_not_expire(self):
        self.assertEqual(("assessed", ["Forklift Licence",
                                       NO_EXPERIENCE_NEEDED], [], []),
                         fit_for_qualification("diploma", ""))

    def test_10_employment_conditions(self):
        # Jobs 1 and 2 share May and June. Job 3 starts after a gap.
        vacancy = {"essential_skills": [], "essential_qualifications": [],
                   "min_experience_months": 24}
        profile = {"skills": [], "qualifications": [],
                   "jobs": [{"start_date": "2023-01-01",
                             "end_date": "2023-06-30"},
                            {"start_date": "2023-05-01",
                             "end_date": "2023-12-31"},
                            {"start_date": "2025-01-01",
                             "end_date": "2025-03-31"}]}
        self.assertEqual(("assessed", [],
                          ["experience: 15 months (24 needed)"], []),
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_11_conditions_in_the_helper_functions(self):
        # The 2025 Forklift Licence is the newest one still valid. The
        # 2027 renewal is in the future and the Driving Licence has a
        # different title.
        driving = licence("completed", "2025-03-01", "")
        driving["title"] = "Driving Licence"
        vacancy = {"essential_skills": [],
                   "essential_qualifications": ["Forklift Licence"],
                   "min_experience_months": 6}
        # Only the job starting in June 2026 counts towards experience.
        profile = {"skills": [],
                   "qualifications": [
                       driving,
                       licence("ongoing", "", ""),
                       licence("completed", "2027-05-01", ""),
                       licence("completed", "2021-05-01", "2024-05-01"),
                       licence("completed", "2024-05-01", "2027-05-01"),
                       licence("completed", "2025-05-01", "2028-05-01"),
                       licence("completed", "2023-05-01", "2027-01-01"),
                       licence("completed", "2018-05-01", "2021-05-01")],
                   "jobs": [{"start_date": "2027-01-04", "end_date": ""},
                            {"start_date": "2026-06-01", "end_date": ""}]}
        self.assertEqual(("assessed", ["Forklift Licence",
                                       "experience: 6 months (6 needed)"],
                          [], []),
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_12_last_date_and_start_day(self):
        vacancy = {"min_experience_months": 7}
        job = {"start_date": "9999-06-01", "end_date": ""}
        result = assess_profile_fit(vacancy, {"jobs": [job]}, "9999-12-31")
        self.assertEqual(["experience: 7 months (7 needed)"], result[1])
        job["start_date"] = "9999-06-02"
        result = assess_profile_fit(vacancy, {"jobs": [job]}, "9999-12-31")
        self.assertEqual(["experience: 6 months (7 needed)"], result[2])

    def test_13_qualification_not_yet_held(self):
        vacancy = {"essential_qualifications": ["Forklift Licence"]}
        profile = {"qualifications": [licence("ongoing", "", "")]}
        result = assess_profile_fit(vacancy, profile, TODAY)
        self.assertEqual(["Forklift Licence: course still ongoing"], result[2])
        profile["qualifications"] = [licence("completed", "2026-12-15",
                                             "2027-12-15")]
        result = assess_profile_fit(vacancy, profile, TODAY)
        self.assertEqual(["Forklift Licence: not yet awarded"], result[2])


if __name__ == "__main__":
    unittest.main()
