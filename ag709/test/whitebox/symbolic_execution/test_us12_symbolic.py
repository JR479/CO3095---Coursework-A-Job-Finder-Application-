"""US12 white-box tests for assess_profile_fit (research component).

Technique: Symbolic Execution
Tool: unittest checks the examples for the path conditions below.

Symbols:
  NS = skills the vacancy needs, NQ = qualifications it needs,
  M = months of experience it needs
  PS, PQ, PJ = the skills, qualifications and jobs on the profile
  T = today

The tree starts with decisions 1 and 2 (-> is the expected result):
  P1  NS and NQ empty, M = 0                      -> "no essential criteria"
  P2  not P1, and PS, PQ and PJ all empty         -> "profile empty"

Even with one skill, one qualification and two jobs, there are
3 x 7 x 2 x 2 = 84 combinations. There are three ways the skill
check can go and seven for the qualification. The jobs can merge or
stay separate, and the total can meet the minimum or fall short.

After P1 and P2 the tree splits into three smaller trees, one per
loop. Keeping the other inputs fixed gives 3 + 7 + 7 = 17 paths.
P18, P20 and P21 check how the helpers count months.

Skill sub-tree (one needed skill s with level N, profile level L):
  P3  s is not in PS                              -> not met
  P4  s is in PS, L < N                           -> not met
  P5  s is in PS, L >= N                          -> met

Qualification sub-tree (one needed title q with expiry date E and
type K). E = "" means the expiry date is missing. P7 to P10 use
completed awards only. If the award date A is given, A <= T.
Pick the newest valid award. If none is valid, use the latest
completed one so the result can explain why it doesn't qualify.
P19 and P22 cover awards still to come and courses still in progress.
  P6  q is not in PQ                              -> not met
  P7  q in PQ, E != "", E < T                     -> not met (expired)
  P8  q in PQ, E = "", K is certificate/licence   -> incomplete
  P9  q in PQ, E != "", E >= T                    -> met
  P10 q in PQ, E = "", K is another type          -> met

Employment sub-tree (jobs that have started, sorted by start date). Job
i runs from s_i to e_i inclusive. Count only up to T for a current job
or one ending after T. Merge jobs that overlap or follow each other
without a gap, then count complete months in each block.
  P11 PJ empty, total = 0, 0 < M                  -> not met
  P12 one job, total >= M                         -> met
  P13 two jobs, s_2 <= e_1 + 1 day (overlap or
      straight after), merged total < M           -> not met
  P14 two jobs, s_2 > e_1 + 1 day (gap),
      total >= M                                  -> met
  P15 one job, total < M                          -> not met
  P16 two jobs, s_2 <= e_1 + 1 day, total >= M    -> met
  P17 two jobs, s_2 > e_1 + 1 day, total < M      -> not met
  P18 one job, s_1 <= T < e_1, total < M          -> not met
      Count from s_1 up to and including the earlier of e_1 and
      T. Starting on 1 January 2026 gives 11 full months by T
      even if e_1 is 31 December 2026.

  P19 only award for q has A > T                  -> not yet awarded
  P22 only record for q is ongoing                -> course still ongoing

T = 2026-12-14 except for P20 and P21. These set T = 9999-12-31
and M = 1. A current job ends at T for the calculation. There is no
next day to add, so the start day decides if December counts.
  P20 s_1 = 9999-12-01, total = 1 = M             -> met
  P21 s_1 = 9999-12-02, total = 0 < M             -> not met

Actual results: 22/22 passed.
"""
import unittest

from jobfinder.search import assess_profile_fit

T = "2026-12-14"
NO_EXPERIENCE_NEEDED = "experience: 0 months (0 needed)"


def run_skill_path(profile_skills):
    """The vacancy needs s = SQL at level N = 3 and nothing else."""
    vacancy = {"essential_skills": [{"name": "SQL", "level": 3}],
               "essential_qualifications": [], "min_experience_months": 0}
    # A job keeps the profile from counting as empty when PS is empty.
    profile = {"skills": profile_skills, "qualifications": [],
               "jobs": [{"start_date": "2026-12-01", "end_date": ""}]}
    return assess_profile_fit(vacancy, profile, T)


def run_qualification_path(profile_qualifications):
    """The vacancy needs q = Food Hygiene and nothing else."""
    vacancy = {"essential_skills": [],
               "essential_qualifications": ["Food Hygiene"],
               "min_experience_months": 0}
    profile = {"skills": [{"name": "SQL", "level": 3}],
               "qualifications": profile_qualifications, "jobs": []}
    return assess_profile_fit(vacancy, profile, T)


def food_hygiene(kind, expiry_date):
    return [{"title": "Food Hygiene", "type": kind, "status": "completed",
             "expiry_date": expiry_date}]


def run_employment_path(jobs):
    """The vacancy needs M = 12 months and nothing else."""
    vacancy = {"essential_skills": [], "essential_qualifications": [],
               "min_experience_months": 12}
    profile = {"skills": [{"name": "SQL", "level": 3}],
               "qualifications": [], "jobs": jobs}
    return assess_profile_fit(vacancy, profile, T)


class TestAssessProfileFitSymbolic(unittest.TestCase):

    def test_p1_no_essential_criteria(self):
        vacancy = {"essential_skills": [], "essential_qualifications": [],
                   "min_experience_months": 0}
        profile = {"skills": [{"name": "SQL", "level": 3}],
                   "qualifications": [], "jobs": []}
        self.assertEqual(("no essential criteria", [], [], []),
                         assess_profile_fit(vacancy, profile, T))

    def test_p2_profile_empty(self):
        vacancy = {"essential_skills": [], "essential_qualifications": [],
                   "min_experience_months": 1}
        profile = {"skills": [], "qualifications": [], "jobs": []}
        self.assertEqual(("profile empty", [], [], []),
                         assess_profile_fit(vacancy, profile, T))

    def test_p3_skill_absent(self):
        self.assertEqual(("assessed", [NO_EXPERIENCE_NEEDED],
                          ["SQL: not on your profile"], []),
                         run_skill_path([]))

    def test_p4_skill_level_below(self):
        # L = 2, N = 3
        self.assertEqual(("assessed", [NO_EXPERIENCE_NEEDED],
                          ["SQL: level 2 but level 3 is needed"], []),
                         run_skill_path([{"name": "SQL", "level": 2}]))

    def test_p5_skill_level_enough(self):
        # L = 3, N = 3
        self.assertEqual(("assessed", ["SQL: level 3",
                                       NO_EXPERIENCE_NEEDED], [], []),
                         run_skill_path([{"name": "SQL", "level": 3}]))

    def test_p6_qualification_absent(self):
        self.assertEqual(("assessed", [NO_EXPERIENCE_NEEDED],
                          ["Food Hygiene: not on your profile"], []),
                         run_qualification_path([]))

    def test_p7_qualification_expired(self):
        # E = 2026-12-13, the day before T
        self.assertEqual(("assessed", [NO_EXPERIENCE_NEEDED],
                          ["Food Hygiene: expired on 2026-12-13"], []),
                         run_qualification_path(
                             food_hygiene("certificate", "2026-12-13")))

    def test_p8_expiry_unknown(self):
        self.assertEqual(("assessed", [NO_EXPERIENCE_NEEDED], [],
                          ["Food Hygiene: expiry date not recorded"]),
                         run_qualification_path(
                             food_hygiene("certificate", "")))

    def test_p9_qualification_in_date(self):
        # E = T
        self.assertEqual(("assessed", ["Food Hygiene",
                                       NO_EXPERIENCE_NEEDED], [], []),
                         run_qualification_path(
                             food_hygiene("certificate", "2026-12-14")))

    def test_p10_qualification_that_cannot_expire(self):
        self.assertEqual(("assessed", ["Food Hygiene",
                                       NO_EXPERIENCE_NEEDED], [], []),
                         run_qualification_path(
                             food_hygiene("diploma", "")))

    def test_p11_no_jobs(self):
        self.assertEqual(("assessed", [],
                          ["experience: 0 months (12 needed)"], []),
                         run_employment_path([]))

    def test_p12_one_job_long_enough(self):
        jobs = [{"start_date": "2025-01-01", "end_date": "2025-12-31"}]
        self.assertEqual(("assessed", ["experience: 12 months (12 needed)"],
                          [], []), run_employment_path(jobs))

    def test_p13_two_overlapping_jobs_too_short(self):
        # The jobs overlap (s_2 < e_1). Together they cover January to
        # August, so the total is 8 months. Adding 5 + 5 would give 10.
        jobs = [{"start_date": "2025-01-01", "end_date": "2025-05-31"},
                {"start_date": "2025-04-01", "end_date": "2025-08-31"}]
        self.assertEqual(("assessed", [],
                          ["experience: 8 months (12 needed)"], []),
                         run_employment_path(jobs))

    def test_p14_two_separate_jobs_long_enough(self):
        jobs = [{"start_date": "2024-01-01", "end_date": "2024-06-30"},
                {"start_date": "2025-01-01", "end_date": "2025-06-30"}]
        self.assertEqual(("assessed", ["experience: 12 months (12 needed)"],
                          [], []), run_employment_path(jobs))

    def test_p15_one_job_too_short(self):
        # January to June is 6 months
        jobs = [{"start_date": "2025-01-01", "end_date": "2025-06-30"}]
        self.assertEqual(("assessed", [],
                          ["experience: 6 months (12 needed)"], []),
                         run_employment_path(jobs))

    def test_p16_two_overlapping_jobs_long_enough(self):
        # The jobs overlap (s_2 < e_1). January to December gives 12
        # months. Adding 9 + 6 would count three months twice.
        jobs = [{"start_date": "2025-01-01", "end_date": "2025-09-30"},
                {"start_date": "2025-07-01", "end_date": "2025-12-31"}]
        self.assertEqual(("assessed", ["experience: 12 months (12 needed)"],
                          [], []), run_employment_path(jobs))

    def test_p17_two_separate_jobs_too_short(self):
        # The gap leaves two separate periods of three months each.
        jobs = [{"start_date": "2024-01-01", "end_date": "2024-03-31"},
                {"start_date": "2025-01-01", "end_date": "2025-03-31"}]
        self.assertEqual(("assessed", [],
                          ["experience: 6 months (12 needed)"], []),
                         run_employment_path(jobs))

    def test_p18_job_ends_after_today(self):
        jobs = [{"start_date": "2026-01-01", "end_date": "2026-12-31"}]
        self.assertEqual(("assessed", [],
                          ["experience: 11 months (12 needed)"], []),
                         run_employment_path(jobs))

    def test_p19_certificate_awarded_tomorrow(self):
        awards = food_hygiene("certificate", "2027-12-15")
        awards[0]["award_date"] = "2026-12-15"
        self.assertEqual(("assessed", [NO_EXPERIENCE_NEEDED],
                          ["Food Hygiene: not yet awarded"], []),
                         run_qualification_path(awards))

    def test_p20_last_day_completes_the_month(self):
        vacancy = {"min_experience_months": 1}
        profile = {"jobs": [{"start_date": "9999-12-01", "end_date": ""}]}
        result = assess_profile_fit(vacancy, profile, "9999-12-31")
        self.assertEqual(("assessed", ["experience: 1 months (1 needed)"],
                          [], []), result)

    def test_p21_one_day_short_of_a_month(self):
        vacancy = {"min_experience_months": 1}
        profile = {"jobs": [{"start_date": "9999-12-02", "end_date": ""}]}
        result = assess_profile_fit(vacancy, profile, "9999-12-31")
        self.assertEqual(("assessed", [],
                          ["experience: 0 months (1 needed)"], []), result)

    def test_p22_course_still_ongoing(self):
        courses = food_hygiene("certificate", "")
        courses[0]["status"] = "ongoing"
        self.assertEqual(("assessed", [NO_EXPERIENCE_NEEDED],
                          ["Food Hygiene: course still ongoing"], []),
                         run_qualification_path(courses))


if __name__ == "__main__":
    unittest.main()
