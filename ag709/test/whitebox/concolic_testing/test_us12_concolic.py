"""US12 white-box tests for assess_profile_fit (research component).

Technique: Concolic Testing
Tool: unittest runs one test per row. See __init__.py for the method.

Run 1 counts 18 months across two jobs. Run 2 cuts the second job to
two months. The total drops to 11, one short of the 12 required, so d9
is true. In run 3 the jobs overlap and cover only 10 months between
them.

The symbolic tests cover a qualification that never expires (P10)
and profiles with one job (P12 and P15).

The vacancy asks for SQL at level 3, a Food Hygiene certificate
and 12 months of experience. In the first run the applicant has
SQL at level 4, a certificate expiring on 2027-06-30 and two
9-month jobs separated by a gap. T = 2026-12-14.
The labels below match the decision numbers in the code.
  d1  nothing essential is listed and no experience is needed
  d2  the profile is empty
  d3  the skill is not on the profile
  d4  the skill level is below the level needed
  d5  the qualification title is absent from the profile
  d6  the expiry date is given and is before T
  d7  the type can expire and no expiry date is given
  d8  there is a previous block of work and the next job starts
      no later than one day after its last day
  d9  the total months are below the months needed
If a row leaves out a decision, it was false or the run skipped it.

Run  Change from run 1                   Path seen               Negated next
1    (none)                              d1 to d9 all false      d9
2    second job cut to 2 months          d9 true                 d8
3    second job starts during the first  d8 true (then d9 true)  d7
4    certificate has no expiry date      d7 true                 d6
5    certificate expired 2026-06-30      d6 true                 d5
6    certificate not on the profile      d5 true                 d4
7    SQL at level 2                      d4 true                 d3
8    SQL not on the profile              d3 true                 d2
9    nothing on the profile              d2 true                 d1
10   vacancy with nothing essential      d1 true                 (see below)

Run 11 changes the second job's end date to 2027-01-31, after T.
Counting only up to T gives 9 + 23 = 32 months, so d9 is false. Run 12
keeps the same jobs and moves T back to 2025-02-28. Only 11 months now
count and d9 is true. The certificate stays valid in both runs.

Run 13 adds a renewal to run 5. The old certificate expired on
2026-06-30, but the renewal starts today (A = T). It meets A <= T,
so d6 is false. Run 14 moves A to tomorrow. With A > T, only the
expired certificate counts and d6 becomes true.

Run 15 needs one month of experience. The two jobs run from 1 to 14
and 15 to 31 December 9999, with T on the 31st. The difference is
15 - 14 = 1, so d8 is true. The whole month counts and d9 is false.
Run 16 changes the second start to the 16th. Now 16 - 14 = 2, so
d8 is false. Neither job lasts a whole month and d9 is true.

Run 17 removes the expired certificate from run 14. The renewal is
still on the profile (d5 is false), but its award date is in the
future (A > T). Run 18 marks the course as ongoing and clears both
dates. The function checks the status before the dates.

Expected results by run
  run 1   SQL, Food Hygiene and experience are all met
  run 2   experience is not met (11 months)
  run 3   experience is not met (10 months)
  run 4   Food Hygiene is incomplete (no expiry date)
  run 5   Food Hygiene is not met (expired)
  run 6   Food Hygiene is not met (not on the profile)
  run 7   SQL is not met (level 2)
  run 8   SQL is not met (not on the profile)
  run 9   "profile empty"
  run 10  "no essential criteria"
  run 11  experience met (32 months)
  run 12  experience not met (11 months)
  run 13  Food Hygiene met on the day of renewal
  run 14  Food Hygiene not met (old certificate expired)
  run 15  experience met (1 month)
  run 16  experience not met (0 months)
  run 17  Food Hygiene not met (not yet awarded)
  run 18  Food Hygiene not met (course still ongoing)

Actual results: 18/18 passed.
"""
import unittest

from jobfinder.search import assess_profile_fit

T = "2026-12-14"
ENOUGH = "experience: 18 months (12 needed)"


def first_vacancy():
    return {"essential_skills": [{"name": "SQL", "level": 3}],
            "essential_qualifications": ["Food Hygiene"],
            "min_experience_months": 12}


def first_profile():
    return {"skills": [{"name": "SQL", "level": 4}],
            "qualifications": [{"title": "Food Hygiene",
                                "type": "certificate",
                                "status": "completed",
                                "expiry_date": "2027-06-30"}],
            "jobs": [{"start_date": "2024-01-01", "end_date": "2024-09-30"},
                     {"start_date": "2025-01-01", "end_date": "2025-09-30"}]}


def renewed_profile(award_date):
    profile = first_profile()
    old = profile["qualifications"][0]
    old["award_date"] = "2025-07-01"
    old["expiry_date"] = "2026-06-30"
    renewal = dict(old)
    renewal["award_date"] = award_date
    renewal["expiry_date"] = "2027-12-31"
    profile["qualifications"].append(renewal)
    return profile


def two_december_jobs(second_start):
    vacancy = {"min_experience_months": 1}
    jobs = [{"start_date": "9999-12-01", "end_date": "9999-12-14"},
            {"start_date": second_start, "end_date": "9999-12-31"}]
    return assess_profile_fit(vacancy, {"jobs": jobs}, "9999-12-31")


class TestAssessProfileFitConcolic(unittest.TestCase):

    def test_run_1_first_input(self):
        self.assertEqual(("assessed", ["SQL: level 4", "Food Hygiene",
                                       ENOUGH], [], []),
                         assess_profile_fit(first_vacancy(),
                                            first_profile(), T))

    def test_run_2_total_below_minimum(self):
        profile = first_profile()
        profile["jobs"][1]["end_date"] = "2025-02-28"
        self.assertEqual(("assessed", ["SQL: level 4", "Food Hygiene"],
                          ["experience: 11 months (12 needed)"], []),
                         assess_profile_fit(first_vacancy(), profile, T))

    def test_run_3_jobs_overlap(self):
        # The two jobs cover January to October, a total of 10 months.
        profile = first_profile()
        profile["jobs"][1] = {"start_date": "2024-07-01",
                              "end_date": "2024-10-31"}
        self.assertEqual(("assessed", ["SQL: level 4", "Food Hygiene"],
                          ["experience: 10 months (12 needed)"], []),
                         assess_profile_fit(first_vacancy(), profile, T))

    def test_run_4_no_expiry_date(self):
        profile = first_profile()
        profile["qualifications"][0]["expiry_date"] = ""
        self.assertEqual(("assessed", ["SQL: level 4", ENOUGH], [],
                          ["Food Hygiene: expiry date not recorded"]),
                         assess_profile_fit(first_vacancy(), profile, T))

    def test_run_5_certificate_expired(self):
        profile = first_profile()
        profile["qualifications"][0]["expiry_date"] = "2026-06-30"
        self.assertEqual(("assessed", ["SQL: level 4", ENOUGH],
                          ["Food Hygiene: expired on 2026-06-30"], []),
                         assess_profile_fit(first_vacancy(), profile, T))

    def test_run_6_certificate_not_on_profile(self):
        profile = first_profile()
        profile["qualifications"] = []
        self.assertEqual(("assessed", ["SQL: level 4", ENOUGH],
                          ["Food Hygiene: not on your profile"], []),
                         assess_profile_fit(first_vacancy(), profile, T))

    def test_run_7_skill_level_too_low(self):
        profile = first_profile()
        profile["skills"][0]["level"] = 2
        self.assertEqual(("assessed", ["Food Hygiene", ENOUGH],
                          ["SQL: level 2 but level 3 is needed"], []),
                         assess_profile_fit(first_vacancy(), profile, T))

    def test_run_8_skill_not_on_profile(self):
        profile = first_profile()
        profile["skills"] = []
        self.assertEqual(("assessed", ["Food Hygiene", ENOUGH],
                          ["SQL: not on your profile"], []),
                         assess_profile_fit(first_vacancy(), profile, T))

    def test_run_9_empty_profile(self):
        profile = {"skills": [], "qualifications": [], "jobs": []}
        self.assertEqual(("profile empty", [], [], []),
                         assess_profile_fit(first_vacancy(), profile, T))

    def test_run_10_no_essential_criteria(self):
        vacancy = {"essential_skills": [], "essential_qualifications": [],
                   "min_experience_months": 0}
        self.assertEqual(("no essential criteria", [], [], []),
                         assess_profile_fit(vacancy, first_profile(), T))

    def test_run_11_second_job_ends_after_today(self):
        profile = first_profile()
        profile["jobs"][1]["end_date"] = "2027-01-31"
        self.assertEqual(("assessed", ["SQL: level 4", "Food Hygiene",
                                       "experience: 32 months (12 needed)"],
                          [], []),
                         assess_profile_fit(first_vacancy(), profile, T))

    def test_run_12_move_clock_back_during_second_job(self):
        profile = first_profile()
        profile["jobs"][1]["end_date"] = "2027-01-31"
        actual = assess_profile_fit(first_vacancy(), profile, "2025-02-28")
        self.assertEqual(("assessed", ["SQL: level 4", "Food Hygiene"],
                          ["experience: 11 months (12 needed)"], []), actual)

    def test_run_13_renewal_awarded_today(self):
        actual = assess_profile_fit(first_vacancy(), renewed_profile(T), T)
        self.assertEqual(("assessed", ["SQL: level 4", "Food Hygiene",
                                       ENOUGH], [], []), actual)

    def test_run_14_renewal_awarded_tomorrow(self):
        profile = renewed_profile("2026-12-15")
        self.assertEqual(("assessed", ["SQL: level 4", ENOUGH],
                          ["Food Hygiene: expired on 2026-06-30"], []),
                         assess_profile_fit(first_vacancy(), profile, T))

    def test_run_15_second_job_starts_the_next_day(self):
        self.assertEqual(("assessed", ["experience: 1 months (1 needed)"],
                          [], []), two_december_jobs("9999-12-15"))

    def test_run_16_one_day_gap(self):
        self.assertEqual(("assessed", [],
                          ["experience: 0 months (1 needed)"], []),
                         two_december_jobs("9999-12-16"))

    def test_run_17_only_future_award(self):
        profile = renewed_profile("2026-12-15")
        profile["qualifications"] = profile["qualifications"][1:]
        self.assertEqual(("assessed", ["SQL: level 4", ENOUGH],
                          ["Food Hygiene: not yet awarded"], []),
                         assess_profile_fit(first_vacancy(), profile, T))

    def test_run_18_ongoing_course(self):
        profile = first_profile()
        course = profile["qualifications"][0]
        course["status"] = "ongoing"
        course["award_date"] = ""
        course["expiry_date"] = ""
        self.assertEqual(("assessed", ["SQL: level 4", ENOUGH],
                          ["Food Hygiene: course still ongoing"], []),
                         assess_profile_fit(first_vacancy(), profile, T))


if __name__ == "__main__":
    unittest.main()
