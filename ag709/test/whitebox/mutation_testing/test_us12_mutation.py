"""US12 white-box tests for assess_profile_fit.

Technique: Mutation Testing
Tool: unittest.

The decision numbers refer to jobfinder/search.py.

Mutant  Decision  Operator  Original                  Changed to
M1      1         COR       ... and needed_months     ... or needed_months
                            == 0                      == 0
M2      4         ROR       level < needed level      level <= needed level
M3      6         COR       expiry given and          expiry given or
                            expiry < today            expiry < today
M4      6         ROR       expiry_date < today       expiry_date <= today
M5      8         ROR       days_between(...) <= 1    days_between(...) < 1
M6      8         SVR       max(..., period[1])       max(..., period[0])
M7      9         ROR       total < needed_months     total <= needed_months
M8      8         ROR       len(merged) > 0           len(merged) != 0
M9      8         SVR       max(merged[-1][1],        max(merged[0][1],
                            period[1])                period[1])
M10     8         ABS       days_between(...) <= 1    abs(days_between(...))
                                                      <= 1

M5 changes what happens when one job starts the day after another
ends. The changed comparison treats them as two separate periods.
K marks a test that fails on the mutant.

        T1   T2   T3   T4
M1      K    K    K    K
M2      K    -    -    -
M3      -    K    -    -
M4      -    K    -    -
M5      -    -    K    -
M6      -    -    K    -
M7      K    K    K    K
M8      -    -    -    -
M9      -    -    -    K
M10     -    -    -    K

M8 is equivalent. A list can't have a negative length, so "!= 0"
and "> 0" both mean it has at least one item.

T4 catches M10 (ABS). The two jobs overlap, so the gap is negative.
Taking its absolute value makes the jobs look separate and counts
the overlap twice.

Mutation score = killed / (total - equivalent) = 9 / (10 - 1) = 100%

The branch_testing tests reach 100% branch coverage but miss M4, M5 and
M9. T2 catches M4 with a certificate that expires today. T3 catches M5
by starting one job the day after the other ends. T4 catches M9 with a
short job inside a longer one after a gap.
AOR was not used because the function itself has no arithmetic.
Today is 2026-12-14.

Expected results on the real code (all four are "assessed" with
nothing in the not met list):
T1  SQL: level 3 is met
T2  First Aid at Work is met on the day it runs out
T3  experience: 12 months (12 needed) is met
T4  experience: 18 months (18 needed) is met

Actual results: 4/4 passed.
"""
import unittest

from jobfinder.search import assess_profile_fit

TODAY = "2026-12-14"


def make_vacancy(skills, qualifications, months):
    return {"essential_skills": skills,
            "essential_qualifications": qualifications,
            "min_experience_months": months}


def certificate(title, expiry_date):
    return {"title": title, "type": "certificate", "status": "completed",
            "expiry_date": expiry_date}


def job(start_date, end_date):
    return {"start_date": start_date, "end_date": end_date}


class TestAssessProfileFitMutation(unittest.TestCase):

    def test_1_skill_at_the_level_needed(self):
        # A skill at exactly the required level still counts.
        vacancy = make_vacancy([{"name": "SQL", "level": 3}], [], 0)
        profile = {"skills": [{"name": "SQL", "level": 3}],
                   "qualifications": [], "jobs": []}
        expected = ("assessed",
                    ["SQL: level 3", "experience: 0 months (0 needed)"],
                    [], [])
        self.assertEqual(expected,
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_2_certificate_expires_today(self):
        # The certificate is valid on its expiry date.
        vacancy = make_vacancy([], ["First Aid at Work"], 0)
        profile = {"skills": [], "jobs": [],
                   "qualifications": [certificate("First Aid at Work",
                                                  "2026-12-14")]}
        expected = ("assessed",
                    ["First Aid at Work", "experience: 0 months (0 needed)"],
                    [], [])
        self.assertEqual(expected,
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_3_second_job_starts_the_next_day(self):
        # Splitting June between jobs gives only 5 + 6 whole months.
        # Joining the dates first gives the full 12.
        vacancy = make_vacancy([], [], 12)
        profile = {"skills": [], "qualifications": [],
                   "jobs": [job("2025-01-01", "2025-06-15"),
                            job("2025-06-16", "2025-12-31")]}
        expected = ("assessed", ["experience: 12 months (12 needed)"],
                    [], [])
        self.assertEqual(expected,
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_4_short_job_inside_a_longer_one_after_a_gap(self):
        # The first job lasts 6 months. The other two cover all of 2022.
        # M9 uses the wrong end date and cuts 2022 short in April,
        # giving 10 months in total instead of 18.
        vacancy = make_vacancy([], [], 18)
        profile = {"skills": [], "qualifications": [],
                   "jobs": [job("2020-01-01", "2020-06-30"),
                            job("2022-01-01", "2022-12-31"),
                            job("2022-03-01", "2022-04-30")]}
        expected = ("assessed", ["experience: 18 months (18 needed)"],
                    [], [])
        self.assertEqual(expected,
                         assess_profile_fit(vacancy, profile, TODAY))


if __name__ == "__main__":
    unittest.main()
