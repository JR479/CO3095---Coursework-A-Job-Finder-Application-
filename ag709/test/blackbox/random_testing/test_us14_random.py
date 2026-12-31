"""US14 black-box tests for assess_work_arrangement.

Technique: Random Testing
Tools: Python random and unittest.

The test can pick Monday twice. Both entries together count as one
available day.
  - the role is on-site, hybrid or remote
  - an office role has 1 to 3 offices, 0 to 5 days a week on site and
    0 to 3 required weekdays
  - a remote role has no offices, no days on site and no required days
  - the seeker can travel to 0 to 3 places, can do 0 to 5 days on site
    and lists 0 to 5 weekdays, which can include repeats
  - places come from five towns and days from Monday to Friday
  - no remote regions (those are in the equivalence partitioning tests)
Each required weekday counts as a day on site, even if the advert
quotes a lower number of days. A fixed seed repeats the same inputs.

Expected results, for every one of the 200 random inputs:
  test 1  the answer is "Practical" when the test's own check says the
          role fits the seeker and "Not practical" when it does not
  test 2  typing the places and days in capital letters does not
          change the answer

Actual results: 2/2 passed.
"""
import random
import unittest

from jobfinder.search import assess_work_arrangement

RUNS = 200
SEED = 3095
PLACES = ["Leicester", "Nottingham", "Derby", "Coventry", "Lincoln"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]


def pick_one(items):
    """Pick one item at random."""
    return items[random.randint(0, len(items) - 1)]


def pick_some(items, count):
    """Pick items at random without choosing the same one twice."""
    left = items[:]
    picked = []
    for number in range(count):
        place = random.randint(0, len(left) - 1)
        picked.append(left[place])
        # Fill the gap with the last item, then drop the last slot.
        left[place] = left[-1]
        left = left[:-1]
    return picked


def random_vacancy():
    arrangement = pick_one(["on-site", "hybrid", "remote"])
    if arrangement == "remote":
        return {"arrangement": "remote", "sites": [], "remote_regions": [],
                "onsite_days": 0, "required_weekdays": []}
    return {"arrangement": arrangement,
            "sites": pick_some(PLACES, random.randint(1, 3)),
            "remote_regions": [],
            "onsite_days": random.randint(0, 5),
            "required_weekdays": pick_some(WEEKDAYS,
                                           random.randint(0, 3))}


def random_seeker(remote_only):
    weekdays = []
    for day in range(random.randint(0, 5)):
        weekdays.append(pick_one(WEEKDAYS))
    return {"remote_only": remote_only, "region": "",
            "locations": pick_some(PLACES, random.randint(0, 3)),
            "onsite_days": random.randint(0, 5),
            "weekdays": weekdays}


def fits(vacancy, seeker):
    """Check the job against the places and days the seeker can manage."""
    if vacancy["arrangement"] == "remote":
        return True
    if seeker["remote_only"]:
        return False
    near = 0
    for site in vacancy["sites"]:
        if site in seeker["locations"]:
            near = near + 1
    if near == 0:
        return False
    needed = max(vacancy["onsite_days"], len(vacancy["required_weekdays"]))
    if needed > seeker["onsite_days"]:
        return False
    free_days = 0
    for day in WEEKDAYS:
        if day in seeker["weekdays"]:
            free_days = free_days + 1
    if needed > free_days:
        return False
    for day in vacancy["required_weekdays"]:
        if day not in seeker["weekdays"]:
            return False
    return True


def verdict(answer):
    """Keep just the answer and leave out the reason."""
    for start in ["Practical", "Not practical", "Unknown"]:
        if answer[0:len(start)] == start:
            return start
    return answer


def upper_case(items):
    result = []
    for item in items:
        result.append(item.upper())
    return result


class TestAssessWorkArrangementRandom(unittest.TestCase):

    def test_practical_exactly_when_the_role_fits(self):
        random.seed(SEED)
        for run in range(RUNS):
            vacancy = random_vacancy()
            seeker = random_seeker(random.randint(1, 4) == 1)
            if fits(vacancy, seeker):
                expected = "Practical"
            else:
                expected = "Not practical"
            answer = assess_work_arrangement(vacancy, seeker)
            self.assertEqual(expected, verdict(answer))

    def test_capital_letters_do_not_change_the_answer(self):
        random.seed(SEED)
        for run in range(RUNS):
            vacancy = random_vacancy()
            seeker = random_seeker(False)
            answer = assess_work_arrangement(vacancy, seeker)
            seeker["locations"] = upper_case(seeker["locations"])
            seeker["weekdays"] = upper_case(seeker["weekdays"])
            self.assertEqual(answer,
                             assess_work_arrangement(vacancy, seeker))


if __name__ == "__main__":
    unittest.main()
