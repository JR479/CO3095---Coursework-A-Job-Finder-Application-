"""US12 black-box tests for assess_profile_fit.

Technique: Random Testing
Tools: Python random and unittest.

Every job lasts a whole number of months. That makes it easy to check
that a month worked in two jobs counts only once. The tests also vary
the skill levels and certificate dates.
  - skill levels from 1 to 5
  - certificate expiry dates up to 400 days either side of today
  - jobs that start on the first day of a month and last a whole
    number of months, between January 2015 and the end of 2024
The seed stays fixed and the tests use 2026-12-14 as today.

Expected results, for every one of the 200 random inputs:
  test 1  the skill is met when the level on the profile is at least
          the level needed, and not met when it is lower
  test 2  the certificate is met while it is in date, not met once it
          has expired and incomplete when it has no expiry date
  test 3  an empty profile gives "profile empty", or "no essential
          criteria" when the vacancy asks for 0 months
  test 4  one job counts its own number of months
  test 5  two jobs count every month that was worked once

Actual results: 5/5 passed.
"""
import random
import unittest
from datetime import datetime, timedelta

from jobfinder.search import assess_profile_fit

TODAY = "2026-12-14"
RUNS = 200
SEED = 3095


def first_day(month_number):
    """The first day of a month, counting January 2015 as month 0."""
    year = 2015 + int(month_number / 12)
    month = month_number % 12 + 1
    return datetime.strptime(str(year) + "-" + str(month) + "-1",
                             "%Y-%m-%d")


def as_text(day):
    """Keep just the YYYY-MM-DD part and drop the time."""
    return str(day)[0:10]


def make_job(first_month, months):
    """Build a job that runs for whole months."""
    last_day = first_day(first_month + months) - timedelta(days=1)
    return {"start_date": as_text(first_day(first_month)),
            "end_date": as_text(last_day)}


def fit_for_jobs(needed_months, jobs):
    vacancy = {"essential_skills": [], "essential_qualifications": [],
               "min_experience_months": needed_months}
    profile = {"skills": [], "qualifications": [], "jobs": jobs}
    return assess_profile_fit(vacancy, profile, TODAY)


class TestAssessProfileFitRandom(unittest.TestCase):

    def test_skill_is_met_only_when_the_level_is_high_enough(self):
        random.seed(SEED)
        for run in range(RUNS):
            needed = random.randint(1, 5)
            level = random.randint(1, 5)
            vacancy = {"essential_skills": [{"name": "SQL",
                                             "level": needed}],
                       "essential_qualifications": [],
                       "min_experience_months": 0}
            profile = {"skills": [{"name": "SQL", "level": level}],
                       "qualifications": [], "jobs": []}
            result = assess_profile_fit(vacancy, profile, TODAY)
            if level >= needed:
                self.assertIn("SQL: level " + str(level), result[1])
            else:
                self.assertIn("SQL: level " + str(level) + " but level "
                              + str(needed) + " is needed", result[2])

    def test_certificate_is_only_met_while_it_is_in_date(self):
        random.seed(SEED)
        for run in range(RUNS):
            days = random.randint(-400, 400)
            today = datetime.strptime(TODAY, "%Y-%m-%d")
            expiry = as_text(today + timedelta(days=days))
            if random.randint(1, 5) == 1:
                expiry = ""
            vacancy = {"essential_skills": [],
                       "essential_qualifications": ["First Aid at Work"],
                       "min_experience_months": 0}
            profile = {"skills": [], "jobs": [],
                       "qualifications": [{"title": "First Aid at Work",
                                           "type": "certificate",
                                           "status": "completed",
                                           "expiry_date": expiry}]}
            result = assess_profile_fit(vacancy, profile, TODAY)
            if expiry == "":
                self.assertEqual(
                    ["First Aid at Work: expiry date not recorded"],
                    result[3])
            elif expiry < TODAY:
                self.assertEqual(
                    ["First Aid at Work: expired on " + expiry], result[2])
            else:
                self.assertIn("First Aid at Work", result[1])

    def test_an_empty_profile_is_never_assessed(self):
        random.seed(SEED)
        for run in range(RUNS):
            vacancy = {"essential_skills": [],
                       "essential_qualifications": [],
                       "min_experience_months": random.randint(0, 24)}
            profile = {"skills": [], "qualifications": [], "jobs": []}
            result = assess_profile_fit(vacancy, profile, TODAY)
            if vacancy["min_experience_months"] == 0:
                self.assertEqual("no essential criteria", result[0])
            else:
                self.assertEqual("profile empty", result[0])

    def test_one_job_counts_its_own_length(self):
        random.seed(SEED)
        for run in range(RUNS):
            months = random.randint(1, 60)
            needed = random.randint(1, 60)
            jobs = [make_job(random.randint(0, 59), months)]
            result = fit_for_jobs(needed, jobs)
            line = ("experience: " + str(months) + " months ("
                    + str(needed) + " needed)")
            if months >= needed:
                self.assertEqual([line], result[1])
            else:
                self.assertEqual([line], result[2])

    def test_two_jobs_count_every_month_worked_once(self):
        random.seed(SEED)
        for run in range(RUNS):
            first_start = random.randint(0, 40)
            first_length = random.randint(1, 24)
            second_start = first_start + random.randint(0, 30)
            second_length = random.randint(1, 24)
            # Listing the months separately avoids counting an overlap twice.
            worked = []
            for month in range(first_start, first_start + first_length):
                worked.append(month)
            for month in range(second_start, second_start + second_length):
                if month not in worked:
                    worked.append(month)
            jobs = [make_job(second_start, second_length),
                    make_job(first_start, first_length)]
            result = fit_for_jobs(1, jobs)
            self.assertEqual(["experience: " + str(len(worked))
                              + " months (1 needed)"], result[1])


if __name__ == "__main__":
    unittest.main()
