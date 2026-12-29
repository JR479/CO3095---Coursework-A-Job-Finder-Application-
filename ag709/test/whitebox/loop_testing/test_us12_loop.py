"""US12 white-box tests for assess_profile_fit.

Technique: Loop Testing
Tools: unittest and coverage.py for the coverage report

The three loops run one after another.
  Loop 1  once for each skill the vacancy needs
  Loop 2  once for each qualification the vacancy needs
  Loop 3  once for each job on the profile that has started
These concatenated loops run independently. Adding a skill leaves the
number of jobs unchanged, for example. The tests change one list at a
time for 1, 2 and m passes. One test skips all three loops. None of the
lists has a fixed limit n for n-1, n and n+1 tests.

The helper functions have four more loops:
  _find_skill          inside Loop 1, once for each skill on the
                       profile until the needed one is found
  _find_qualification  inside Loop 2, once for each qualification on
                       the profile
  _employment_periods  before Loop 3, once for each job on the profile
  _total_months        after Loop 3, once for each block of work that
                       is left when the jobs have been joined up
For the first two helpers, one required skill and one required
qualification keep each outer loop at one pass. The inner loops check 0,
1, 2 or 3 entries. For Loop 3, _employment_periods reads two overlapping
jobs separately but _total_months counts them as one block.
Today is 2026-12-14.

Expected results:
  All three loops skipped: nothing is met, and 0 months is not
          enough experience
  Loop 1  1 pass: SQL met. 2 passes: SQL met and Python not met.
          4 passes: SQL and Excel met, Python and Java not met
  Loop 2  1 pass: the degree met. 2 passes: the degree met and First
          Aid at Work not met. 3 passes: the same and Driving Licence
          not met
  Loop 3  1 pass: 3 months. 2 passes: 5 months. 4 passes: 11 months,
          because the two jobs that overlap are only counted once and
          the job in 2027 has not started
  Inner loops  skipped: SQL and the degree not met, because neither is
          on the profile. 1, 2 and 3 passes: both met

Actual results: 13/13 passed.
"""
import unittest

from jobfinder.search import assess_profile_fit

TODAY = "2026-12-14"
NO_EXPERIENCE = "experience: 0 months (1 needed)"
SKILLS = ["SQL", "Python", "Excel", "Java"]
TITLES = ["BSc Computer Science", "First Aid at Work", "Driving Licence"]


def fit_for_skills(number):
    """Require level 2 in the first `number` skills in SKILLS.

    SQL and Excel are above level 2. Python is below it and Java is
    missing.
    """
    needed = []
    for name in SKILLS[:number]:
        needed.append({"name": name, "level": 2})
    vacancy = {"essential_skills": needed, "essential_qualifications": [],
               "min_experience_months": 1}
    profile = {"skills": [{"name": "SQL", "level": 3},
                          {"name": "Python", "level": 1},
                          {"name": "Excel", "level": 3}],
               "qualifications": [], "jobs": []}
    return assess_profile_fit(vacancy, profile, TODAY)


def fit_for_qualifications(number):
    """Check the first `number` qualifications in TITLES.

    The applicant has the degree, an expired first aid certificate and no
    driving licence.
    """
    held = [{"title": "BSc Computer Science", "type": "degree",
             "status": "completed", "expiry_date": ""},
            {"title": "First Aid at Work", "type": "certificate",
             "status": "completed", "expiry_date": "2026-01-31"}]
    vacancy = {"essential_skills": [],
               "essential_qualifications": TITLES[:number],
               "min_experience_months": 1}
    profile = {"skills": [], "qualifications": held, "jobs": []}
    return assess_profile_fit(vacancy, profile, TODAY)


def fit_for_jobs(jobs):
    vacancy = {"essential_skills": [], "essential_qualifications": [],
               "min_experience_months": 1}
    profile = {"skills": [{"name": "SQL", "level": 3}],
               "qualifications": [], "jobs": jobs}
    return assess_profile_fit(vacancy, profile, TODAY)


def job(start_date, end_date):
    return {"start_date": start_date, "end_date": end_date}


def fit_for_one_of_each(names, titles):
    """Look for SQL and a computer science degree."""
    skills = []
    for name in names:
        skills.append({"name": name, "level": 3})
    held = []
    for title in titles:
        held.append({"title": title, "type": "degree",
                     "status": "completed", "expiry_date": ""})
    vacancy = {"essential_skills": [{"name": "SQL", "level": 2}],
               "essential_qualifications": ["BSc Computer Science"],
               "min_experience_months": 1}
    profile = {"skills": skills, "qualifications": held,
               "jobs": [job("2025-01-01", "2025-03-31")]}
    return assess_profile_fit(vacancy, profile, TODAY)


class TestAssessProfileFitLoop(unittest.TestCase):

    # result[1] lists what the applicant meets and result[2] what they
    # lack.

    def test_all_three_loops_skipped(self):
        # No skills or qualifications to check and no jobs to count.
        result = fit_for_jobs([])
        self.assertEqual([], result[1])
        self.assertEqual([NO_EXPERIENCE], result[2])

    # Loop 1: skills needed

    def test_loop_1_one_pass(self):
        self.assertEqual(["SQL: level 3"], fit_for_skills(1)[1])

    def test_loop_1_two_passes(self):
        result = fit_for_skills(2)
        self.assertEqual(["SQL: level 3"], result[1])
        self.assertEqual(["Python: level 1 but level 2 is needed",
                          NO_EXPERIENCE], result[2])

    def test_loop_1_four_passes(self):
        result = fit_for_skills(4)
        self.assertEqual(["SQL: level 3", "Excel: level 3"], result[1])
        self.assertEqual(["Python: level 1 but level 2 is needed",
                          "Java: not on your profile", NO_EXPERIENCE],
                         result[2])

    # Loop 2: qualifications needed

    def test_loop_2_one_pass(self):
        self.assertEqual(["BSc Computer Science"],
                         fit_for_qualifications(1)[1])

    def test_loop_2_two_passes(self):
        result = fit_for_qualifications(2)
        self.assertEqual(["BSc Computer Science"], result[1])
        self.assertEqual(["First Aid at Work: expired on 2026-01-31",
                          NO_EXPERIENCE], result[2])

    def test_loop_2_three_passes(self):
        result = fit_for_qualifications(3)
        self.assertEqual(["BSc Computer Science"], result[1])
        self.assertEqual(["First Aid at Work: expired on 2026-01-31",
                          "Driving Licence: not on your profile",
                          NO_EXPERIENCE], result[2])

    # Loop 3: jobs on the profile

    def test_loop_3_one_pass(self):
        jobs = [job("2025-01-01", "2025-03-31")]
        self.assertEqual(["experience: 3 months (1 needed)"],
                         fit_for_jobs(jobs)[1])

    def test_loop_3_two_passes(self):
        jobs = [job("2025-01-01", "2025-03-31"),
                job("2025-06-01", "2025-07-31")]
        self.assertEqual(["experience: 5 months (1 needed)"],
                         fit_for_jobs(jobs)[1])

    def test_loop_3_four_passes(self):
        # The 2027 job is still in the future. Of the four jobs left, two
        # share July 2025. Counting it once gives 3 + 4 + 4 months.
        jobs = [job("2027-01-04", ""),
                job("2025-01-01", "2025-03-31"),
                job("2025-06-01", "2025-07-31"),
                job("2025-07-01", "2025-09-30"),
                job("2026-01-01", "2026-04-30")]
        self.assertEqual(["experience: 11 months (1 needed)"],
                         fit_for_jobs(jobs)[1])

    # The vacancy asks for one skill and one qualification. Putting them
    # last makes each helper check the full list.

    def test_inner_loops_skipped(self):
        self.assertEqual(["SQL: not on your profile",
                          "BSc Computer Science: not on your profile"],
                         fit_for_one_of_each([], [])[2])

    def test_inner_loops_two_passes_and_one_pass(self):
        # SQL comes second and the degree comes first.
        self.assertEqual(["SQL: level 3", "BSc Computer Science",
                          "experience: 3 months (1 needed)"],
                         fit_for_one_of_each(["Excel", "SQL"],
                                             ["BSc Computer Science"])[1])

    def test_inner_loops_three_passes(self):
        self.assertEqual(["SQL: level 3", "BSc Computer Science",
                          "experience: 3 months (1 needed)"],
                         fit_for_one_of_each(["Excel", "Java", "SQL"],
                                             ["MSc Data Science",
                                              "BA History",
                                              "BSc Computer Science"])[1])


if __name__ == "__main__":
    unittest.main()
