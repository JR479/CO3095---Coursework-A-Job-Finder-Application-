"""US12 black-box tests for assess_profile_fit.

Technique: Boundary Value Analysis
Tools: unittest and coverage.py

Each test covers one row. Today is 2026-12-14 unless the row says
otherwise. A certificate that expires today still counts. One awarded
tomorrow cannot count yet.

Boundary                       Values tested             Expected
skill level against the level  2 / 3 / 4 when 3 is      not met / met / met
needed, and the lowest and     needed, 1 when 1 is
highest levels (1 and 5)       needed, 5 when 5 is       met / met
                               needed
expiry date against today      yesterday / today /       expired / met / met
                               tomorrow
award date against today       yesterday / today /       met / met /
                               tomorrow                  not awarded yet
months of experience (12)      11 / 12 / 13              not met / met / met
current job started (12        16 Dec 2025 /             not met / met
months needed)                 15 Dec 2025
saved end date against today   yesterday / today /       11 months in
for a job begun 16 Dec 2025    tomorrow                  all three cases
gap between two jobs           -1 (they share a day)     joined / joined
                               / 0 days / 1 day          / separate
start of a new job after one   today / tomorrow          joined, 12 months
that ended yesterday (begun                              met / not started,
15 Dec 2025)                                             11 months not met
today is the last date the     current job from 15 Jun   met, without an
app can use (31 Dec 9999)      9999 (6 months needed)    error
last full month of year 9999   job starts 1 or 2 Dec     1 / 0 months
                               and ends 31 Dec
number of requirements         0 / 1                     no criteria /
                                                         assessed
items on the profile           0 / 1                     profile empty /
                                                         assessed

Actual results: 12/12 passed.
"""
import unittest

from jobfinder.search import assess_profile_fit

TODAY = "2026-12-14"


def fit_for_skill(needed_level, profile_level):
    """Compare the SQL level on the profile with the level needed."""
    vacancy = {"essential_skills": [{"name": "SQL", "level": needed_level}],
               "essential_qualifications": [], "min_experience_months": 0}
    profile = {"skills": [{"name": "SQL", "level": profile_level}],
               "qualifications": [], "jobs": []}
    return assess_profile_fit(vacancy, profile, TODAY)


def fit_for_expiry(expiry_date):
    """Check the certificate using the given expiry date."""
    vacancy = {"essential_skills": [],
               "essential_qualifications": ["First Aid at Work"],
               "min_experience_months": 0}
    profile = {"skills": [], "jobs": [],
               "qualifications": [{"title": "First Aid at Work",
                                   "type": "certificate",
                                   "status": "completed",
                                   "expiry_date": expiry_date}]}
    return assess_profile_fit(vacancy, profile, TODAY)


def fit_for_jobs(needed_months, jobs):
    """Check whether the jobs add up to enough months of work."""
    vacancy = {"essential_skills": [], "essential_qualifications": [],
               "min_experience_months": needed_months}
    profile = {"skills": [], "qualifications": [], "jobs": jobs}
    return assess_profile_fit(vacancy, profile, TODAY)


def job(start_date, end_date):
    return {"start_date": start_date, "end_date": end_date}


class TestAssessProfileFitBVA(unittest.TestCase):

    # result[1] lists requirements met, result[2] those missed.

    def test_skill_levels_around_the_level_needed_and_at_the_ends(self):
        result = fit_for_skill(3, 2)
        self.assertIn("SQL: level 2 but level 3 is needed", result[2])
        result = fit_for_skill(3, 3)
        self.assertIn("SQL: level 3", result[1])
        result = fit_for_skill(3, 4)
        self.assertIn("SQL: level 4", result[1])
        # The scale runs from level 1 to level 5.
        result = fit_for_skill(1, 1)
        self.assertIn("SQL: level 1", result[1])
        result = fit_for_skill(5, 5)
        self.assertIn("SQL: level 5", result[1])

    def test_certificate_expiring_yesterday_today_and_tomorrow(self):
        result = fit_for_expiry("2026-12-13")
        self.assertIn("First Aid at Work: expired on 2026-12-13", result[2])
        # The certificate is valid until the end of today.
        result = fit_for_expiry("2026-12-14")
        self.assertIn("First Aid at Work", result[1])
        result = fit_for_expiry("2026-12-15")
        self.assertIn("First Aid at Work", result[1])

    def test_award_yesterday_today_and_tomorrow(self):
        vacancy = {"essential_qualifications": ["First Aid at Work"]}
        award = {"title": "First Aid at Work", "type": "certificate",
                 "status": "completed", "expiry_date": "2028-12-31"}
        profile = {"qualifications": [award]}
        for day in ["2026-12-13", "2026-12-14"]:
            award["award_date"] = day
            result = assess_profile_fit(vacancy, profile, TODAY)
            self.assertIn("First Aid at Work", result[1])
        award["award_date"] = "2026-12-15"
        result = assess_profile_fit(vacancy, profile, TODAY)
        self.assertIn("First Aid at Work: not yet awarded", result[2])

    def test_one_month_short_of_at_and_over_the_minimum(self):
        result = fit_for_jobs(12, [job("2025-01-01", "2025-11-30")])
        self.assertEqual(["experience: 11 months (12 needed)"], result[2])
        result = fit_for_jobs(12, [job("2025-01-01", "2025-12-31")])
        self.assertEqual(["experience: 12 months (12 needed)"], result[1])
        result = fit_for_jobs(12, [job("2025-01-01", "2026-01-31")])
        self.assertEqual(["experience: 13 months (12 needed)"], result[1])

    def test_current_job_one_day_short_of_and_at_the_minimum(self):
        # Today counts too. From 15 Dec 2025 to 14 Dec 2026 is a full year.
        result = fit_for_jobs(12, [job("2025-12-16", "")])
        self.assertEqual(["experience: 11 months (12 needed)"], result[2])
        result = fit_for_jobs(12, [job("2025-12-15", "")])
        self.assertEqual(["experience: 12 months (12 needed)"], result[1])

    def test_end_date_yesterday_today_and_tomorrow(self):
        # The 12th month ends tomorrow, even if the saved job runs that far.
        for end in ["2026-12-13", "2026-12-14", "2026-12-15"]:
            result = fit_for_jobs(12, [job("2025-12-16", end)])
            self.assertEqual(["experience: 11 months (12 needed)"], result[2])

    def test_second_job_starting_the_next_day_or_after_a_day_off(self):
        # Both jobs include 20 January. Count it once.
        jobs = [job("2025-01-01", "2025-01-20"),
                job("2025-01-20", "2025-02-10")]
        result = fit_for_jobs(1, jobs)
        self.assertEqual(["experience: 1 months (1 needed)"], result[1])
        # With no gap on 21 January, the jobs cover a full month.
        jobs = [job("2025-01-01", "2025-01-20"),
                job("2025-01-21", "2025-02-10")]
        result = fit_for_jobs(1, jobs)
        self.assertEqual(["experience: 1 months (1 needed)"], result[1])
        # A one-day gap leaves two jobs shorter than a month each.
        jobs = [job("2025-01-01", "2025-01-20"),
                job("2025-01-22", "2025-02-10")]
        result = fit_for_jobs(1, jobs)
        self.assertEqual(["experience: 0 months (1 needed)"], result[2])

    def test_new_job_starting_today_or_tomorrow(self):
        # Starting today completes the 12th month. A job starting tomorrow
        # adds no time yet.
        jobs = [job("2025-12-15", "2026-12-13"), job("2026-12-14", "")]
        result = fit_for_jobs(12, jobs)
        self.assertEqual(["experience: 12 months (12 needed)"], result[1])
        jobs = [job("2025-12-15", "2026-12-13"), job("2026-12-15", "")]
        result = fit_for_jobs(12, jobs)
        self.assertEqual(["experience: 11 months (12 needed)"], result[2])

    def test_today_is_the_last_date_the_app_can_use(self):
        # Python cannot add another day to 9999-12-31.
        vacancy = {"essential_skills": [], "essential_qualifications": [],
                   "min_experience_months": 6}
        profile = {"skills": [], "qualifications": [],
                   "jobs": [job("9999-06-15", "")]}
        result = assess_profile_fit(vacancy, profile, "9999-12-31")
        self.assertEqual(["experience: 6 months (6 needed)"], result[1])

    def test_one_month_ending_on_the_last_possible_day(self):
        vacancy = {"min_experience_months": 1}
        profile = {"jobs": [job("9999-12-01", "9999-12-31")]}
        result = assess_profile_fit(vacancy, profile, "9999-12-31")
        self.assertEqual(["experience: 1 months (1 needed)"], result[1])
        profile["jobs"] = [job("9999-12-02", "9999-12-31")]
        result = assess_profile_fit(vacancy, profile, "9999-12-31")
        self.assertEqual(["experience: 0 months (1 needed)"], result[2])

    def test_vacancy_with_no_requirements_and_with_one(self):
        result = fit_for_jobs(0, [job("2025-01-01", "2025-12-31")])
        self.assertEqual(("no essential criteria", [], [], []), result)
        result = fit_for_jobs(1, [job("2025-01-01", "2025-12-31")])
        self.assertEqual("assessed", result[0])

    def test_profile_with_nothing_on_it_and_with_one_job(self):
        result = fit_for_jobs(1, [])
        self.assertEqual(("profile empty", [], [], []), result)
        result = fit_for_jobs(1, [job("2025-01-01", "2025-01-31")])
        self.assertEqual(["experience: 1 months (1 needed)"], result[1])


if __name__ == "__main__":
    unittest.main()
