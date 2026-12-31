"""BLACK-BOX TEST: RANDOM TESTING for US06 save_employment_record.
Technique: random testing with the input space constrained.
Random jobs are made from small pools of useful values and from random
dates around today, with a fixed seed so every run is the same. The
oracle is a set of properties that must hold for every random input."""
import random
import unittest
from datetime import date, timedelta

from jobfinder import accounts

TODAY = "2026-12-14"
NO_JOB = "Error: there is no job with that id on your profile"
BLANK = "Error: the employer and the job title are both needed"
BAD_START = "Error: the start date must be a real date (YYYY-MM-DD)"
FUTURE_START = "Error: the start date is in the future"
CURRENT_END = "Error: a current job cannot have an end date"
NEEDS_END = "Error: a past job needs an end date (YYYY-MM-DD)"
END_FIRST = "Error: the end date is before the start date"
FUTURE_END = "Error: a past job cannot end in the future"
DUPLICATE = "Error: this job is already on your profile"


def make_profile():
    """A profile with one past job (U1-J1) and one current job (U1-J2)."""
    return {"id": "U1", "revision": 4, "jobs": [
        {"id": "U1-J1", "employer": "City Library", "title": "Assistant",
         "start_date": "2023-06-01", "end_date": "2024-05-31",
         "current": False},
        {"id": "U1-J2", "employer": "DataWorks", "title": "Intern",
         "start_date": "2024-07-01", "end_date": "", "current": True}]}


def make_job(**changes):
    """A valid new past job, with any changes given."""
    job = {"id": "", "employer": "Corner Cafe", "title": "Barista",
           "start_date": "2025-01-10", "end_date": "2025-06-30",
           "current": False}
    job.update(changes)
    return job


def save(profile, **changes):
    return accounts.save_employment_record(profile, make_job(**changes),
                                           TODAY)


SEED = 2026
RUNS = 4000
IDS = ["", "", "", "U1-J1", "U1-J2", "U1-J9"]
EMPLOYERS = ["City Library", "city library", "DataWorks", "Corner Cafe",
             "Corner Cafe", "", "  "]
TITLES = ["Assistant", "ASSISTANT", "Intern", "Barista", "Barista", ""]


def random_date(rng, first=-1500, last=60):
    """A date some days from today, or sometimes text that is not one."""
    day = date.fromisoformat(TODAY) + timedelta(rng.randint(first, last))
    return day.isoformat()


def random_job(rng):
    start = rng.choice(["2023-06-01", "2024-07-01", random_date(rng),
                        random_date(rng), random_date(rng, -2, 2),
                        "2025-02-30", ""])
    current = rng.random() < 0.4
    end = rng.choice([random_date(rng), random_date(rng, -2, 2), start, "",
                      "soon"])
    if current and rng.random() < 0.8:
        end = ""
    return make_job(id=rng.choice(IDS), employer=rng.choice(EMPLOYERS),
                    title=rng.choice(TITLES), start_date=start,
                    end_date=end, current=current)


def random_valid_job(rng, number):
    """A new job that meets every rule. The number makes it unique."""
    dates = sorted([random_date(rng, -3000, 0), random_date(rng, -3000, 0)])
    current = rng.random() < 0.5
    return make_job(employer="Employer %d" % number, current=current,
                    start_date=dates[0], end_date="" if current
                    else dates[1])


class TestJobRandom(unittest.TestCase):

    def test_properties_hold_for_random_inputs(self):
        rng = random.Random(SEED)
        seen = set()
        for _ in range(RUNS):
            profile, job = make_profile(), random_job(rng)
            before = dict(job)
            message = accounts.save_employment_record(profile, job, TODAY)
            info = (before, message)
            seen.add(message.split(":")[0] if message.startswith("Job")
                     else message)
            if message.startswith("Error: "):
                # an error never changes the profile
                self.assertEqual(profile, make_profile(), info)
                continue
            # every saved job makes sense
            self.assertEqual(message, "Job saved: " + before["title"]
                             + " at " + before["employer"])
            self.assertLessEqual(before["start_date"], TODAY, info)
            if before["current"]:
                self.assertEqual(before["end_date"], "", info)
            else:
                self.assertLessEqual(before["start_date"],
                                     before["end_date"], info)
                self.assertLessEqual(before["end_date"], TODAY, info)
            # a new job adds one, an edit does not, and ids stay unique
            count = 3 if before["id"] == "" else 2
            self.assertEqual(len(profile["jobs"]), count, info)
            self.assertEqual(len({j["id"] for j in profile["jobs"]}),
                             count, info)
            # no two jobs have the same employer, title and start date
            self.assertEqual(len({(j["employer"].lower(),
                                   j["title"].lower(), j["start_date"])
                                  for j in profile["jobs"]}), count, info)
            self.assertEqual(profile["revision"], 5, info)
        # the random inputs reached all nine errors and the success
        self.assertEqual(seen, {NO_JOB, BLANK, BAD_START, FUTURE_START,
                                CURRENT_END, NEEDS_END, END_FIRST,
                                FUTURE_END, DUPLICATE, "Job saved"})

    def test_a_valid_job_is_always_saved_and_only_once(self):
        rng = random.Random(SEED + 1)
        for number in range(500):
            profile, job = make_profile(), random_valid_job(rng, number)
            self.assertTrue(accounts.save_employment_record(
                profile, dict(job), TODAY).startswith("Job saved"), job)
            self.assertEqual(accounts.save_employment_record(
                profile, dict(job), TODAY), DUPLICATE, job)

    def test_a_long_random_sequence_of_adds_and_edits(self):
        rng = random.Random(SEED + 2)
        profile = {"id": "U5", "revision": 0, "jobs": []}
        expected = {}
        for number in range(300):
            job = random_valid_job(rng, number)
            if expected and rng.random() < 0.5:
                job["id"] = rng.choice(sorted(expected))
            self.assertTrue(accounts.save_employment_record(
                profile, job, TODAY).startswith("Job saved"))
            expected[job["id"]] = dict(job)
            self.assertEqual(profile["revision"], number + 1)
        self.assertEqual({j["id"]: j for j in profile["jobs"]}, expected)


if __name__ == "__main__":
    unittest.main()
