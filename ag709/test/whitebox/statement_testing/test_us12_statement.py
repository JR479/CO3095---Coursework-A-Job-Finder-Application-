"""US12 white-box tests for assess_profile_fit.

Technique: Statement Testing
Tools: unittest and coverage.py for statement coverage

Tests 1 to 5 cover assess_profile_fit. Test 6 checks the last day Python
can store, 31 December 9999. Normally _contract_months adds a day to
include the end date. Here it has to count December another way.
  test 1  the return after decision 1
  test 2  the return after decision 2
  test 3  every statement in and after the three loops except the last
          "met" line and the two lines in test 5: a profile with met,
          missing, expired and incomplete requirements and too little
          experience
  test 4  the "met" line for experience after decision 9, and the
          "continue" in the helper function _employment_periods for a
          job that has not started
  test 5  the two "not met" lines for a qualification that has not
          been awarded yet: an award date after today and a course
          that is still ongoing
  test 6  _contract_months counts the final day of year 9999
Today is 2026-12-14 except in test 6.

Expected results:
  test 1  "no essential criteria" with three empty lists
  test 2  "profile empty" with three empty lists
  test 3  "assessed" with 2 lines met, 5 not met and 1 incomplete
  test 4  "assessed" with the experience line (15 months) met
  test 5  BSc Computing not yet awarded, MSc Maths still ongoing
  test 6  2 complete months of experience

Actual results: 6/6 passed.
"""
import unittest

from jobfinder.search import assess_profile_fit

TODAY = "2026-12-14"


def qualification(title, kind, expiry_date):
    return {"title": title, "type": kind, "status": "completed",
            "expiry_date": expiry_date}


class TestAssessProfileFitStatement(unittest.TestCase):

    def test_vacancy_without_essential_criteria(self):
        vacancy = {"essential_skills": [], "essential_qualifications": [],
                   "min_experience_months": 0}
        profile = {"skills": [{"name": "SQL", "level": 3}],
                   "qualifications": [], "jobs": []}
        self.assertEqual(("no essential criteria", [], [], []),
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_empty_profile(self):
        vacancy = {"essential_skills": [{"name": "SQL", "level": 3}],
                   "essential_qualifications": [],
                   "min_experience_months": 0}
        profile = {"skills": [], "qualifications": [], "jobs": []}
        self.assertEqual(("profile empty", [], [], []),
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_profile_with_every_kind_of_answer(self):
        vacancy = {"essential_skills": [{"name": "Python", "level": 3},
                                        {"name": "SQL", "level": 3},
                                        {"name": "Excel", "level": 2}],
                   "essential_qualifications": ["Driving Licence",
                                                "First Aid at Work",
                                                "ISTQB Foundation",
                                                "BSc Computer Science"],
                   "min_experience_months": 24}
        profile = {
            "skills": [{"name": "SQL", "level": 2},
                       {"name": "Excel", "level": 4}],
            "qualifications": [
                qualification("First Aid at Work", "certificate",
                              "2026-03-01"),
                qualification("ISTQB Foundation", "certificate", ""),
                qualification("BSc Computer Science", "degree", "")],
            # The first two jobs overlap. Count the shared months once.
            "jobs": [{"start_date": "2023-06-01", "end_date": "2024-05-31"},
                     {"start_date": "2024-03-01", "end_date": "2024-08-31"},
                     {"start_date": "2026-07-01", "end_date": ""}]}
        expected = (
            "assessed",
            ["Excel: level 4", "BSc Computer Science"],
            ["Python: not on your profile",
             "SQL: level 2 but level 3 is needed",
             "Driving Licence: not on your profile",
             "First Aid at Work: expired on 2026-03-01",
             "experience: 20 months (24 needed)"],
            ["ISTQB Foundation: expiry date not recorded"])
        self.assertEqual(expected,
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_enough_experience(self):
        vacancy = {"essential_skills": [], "essential_qualifications": [],
                   "min_experience_months": 12}
        # The first job starts in the future, so only the second counts.
        profile = {"skills": [], "qualifications": [],
                   "jobs": [{"start_date": "2027-01-04", "end_date": ""},
                            {"start_date": "2023-06-01",
                             "end_date": "2024-08-31"}]}
        self.assertEqual(("assessed", ["experience: 15 months (12 needed)"],
                          [], []),
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_future_award_and_ongoing_course(self):
        award = qualification("BSc Computing", "degree", "")
        award["award_date"] = "2027-07-01"
        course = qualification("MSc Maths", "degree", "")
        course["status"] = "ongoing"
        vacancy = {"essential_qualifications": ["BSc Computing", "MSc Maths"]}
        profile = {"qualifications": [award, course]}
        result = assess_profile_fit(vacancy, profile, TODAY)
        self.assertEqual(["BSc Computing: not yet awarded",
                          "MSc Maths: course still ongoing"], result[2])

    def test_last_possible_date(self):
        vacancy = {"min_experience_months": 2}
        profile = {"jobs": [{"start_date": "9999-11-01", "end_date": ""}]}
        result = assess_profile_fit(vacancy, profile, "9999-12-31")
        self.assertEqual(["experience: 2 months (2 needed)"], result[1])


if __name__ == "__main__":
    unittest.main()
