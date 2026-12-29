"""US10 black-box tests for group_open_vacancies.

Technique: Random Testing
Tools: Python random and unittest.

The right number of jobs can still hide a mistake. One job could
appear twice while another goes missing. Test 1 checks the IDs and
deadlines. Test 2 checks the application labels.
  - a list of 0 to 15 vacancies
  - status is draft, published or closed (published twice as likely)
  - publish dates from 30 days before today to 10 days after
  - deadlines from 10 days before today to 40 days after, or blank
A fixed seed repeats the same lists. Today is 2026-12-14.

Expected results, for every one of the 200 random lists:
  test 1  each open vacancy appears once, with no other vacancies
          shown, and the deadlines belong in their groups
  test 2  the status is "applied" for the ids in the applied list and
          "not applied" for the others

Actual results: 2/2 passed.
"""
import random
import unittest
from datetime import datetime, timedelta

from jobfinder.search import group_open_vacancies

TODAY = "2026-12-14"
IN_SEVEN_DAYS = "2026-12-21"
RUNS = 200
SEED = 3095


def pick_one(items):
    """Pick one item at random."""
    return items[random.randint(0, len(items) - 1)]


def random_date(earliest, latest):
    """A date between `earliest` and `latest` days away from today."""
    days = random.randint(earliest, latest)
    day = datetime.strptime(TODAY, "%Y-%m-%d") + timedelta(days=days)
    # Keep just the YYYY-MM-DD part and drop the time.
    return str(day)[0:10]


def random_vacancies():
    vacancies = []
    for number in range(random.randint(0, 15)):
        deadline = random_date(-10, 40)
        if random.randint(1, 5) == 1:
            deadline = ""
        vacancies.append({
            "id": "V" + str(number), "title": "Job " + str(number),
            "status": pick_one(["draft", "published", "published",
                                "closed"]),
            "publish_date": random_date(-30, 10), "deadline": deadline})
    return vacancies


class TestGroupOpenVacanciesRandom(unittest.TestCase):

    def test_open_vacancies_and_deadline_groups(self):
        random.seed(SEED)
        for run in range(RUNS):
            vacancies = random_vacancies()
            expected_ids = []
            for vacancy in vacancies:
                deadline = vacancy["deadline"]
                if (vacancy["status"] == "published"
                        and vacancy["publish_date"] <= TODAY
                        and (deadline == "" or deadline >= TODAY)):
                    expected_ids.append(vacancy["id"])

            groups = group_open_vacancies(vacancies, [], TODAY)
            actual_ids = []
            for name in groups:
                for item in groups[name]:
                    actual_ids.append(item["id"])
            self.assertEqual(sorted(expected_ids), sorted(actual_ids))

            for item in groups["no deadline"]:
                self.assertEqual("", item["deadline"])
            for item in groups["closing today"]:
                self.assertEqual(TODAY, item["deadline"])
            for item in groups["closing soon"]:
                self.assertEqual(
                    True, TODAY < item["deadline"] <= IN_SEVEN_DAYS)
            for item in groups["new"] + groups["later"]:
                self.assertEqual(True, item["deadline"] > IN_SEVEN_DAYS)

    def test_status_follows_the_applied_list(self):
        random.seed(SEED)
        for run in range(RUNS):
            vacancies = random_vacancies()
            applied = []
            for vacancy in vacancies:
                if random.randint(1, 3) == 1:
                    applied.append(vacancy["id"])
            groups = group_open_vacancies(vacancies, applied, TODAY)
            for name in groups:
                for item in groups[name]:
                    if item["id"] in applied:
                        self.assertEqual("applied", item["status"])
                    else:
                        self.assertEqual("not applied", item["status"])


if __name__ == "__main__":
    unittest.main()
