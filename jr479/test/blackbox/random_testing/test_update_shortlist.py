"""US19: black-box random testing.

Five groups of 40 independently generated input trials (200 in total).
A fixed seed makes a failing trial reproducible. Expected results follow
the shortlist requirements; the generator never uses the function under
test to calculate its expectations.
"""
import random
import string
import unittest
from copy import deepcopy

from jobfinder.applications import update_shortlist


class TestUpdateShortlistRandomTesting(unittest.TestCase):
    SEED = 19
    TRIALS_PER_GROUP = 40

    def setUp(self):
        self.rng = random.Random(self.SEED)

    def random_notes(self, minimum=0, maximum=200):
        length = self.rng.randint(minimum, maximum)
        return "".join(self.rng.choices(string.ascii_letters + " ", k=length))

    def make_data(self, state="absent", status="published"):
        """Generate a fresh vacancy and an independent shortlist."""
        vacancy_id = "V" + str(self.rng.randint(1000, 9999))
        vacancy = {"id": vacancy_id,
                   "title": "Role " + str(self.rng.randint(1, 999)),
                   "organisation": "Example Ltd",
                   "status": "published"}
        other = {"id": "OTHER", "title": "Other role",
                 "organisation": "Example Ltd", "status": "published"}
        vacancies = [dict(other)]
        if status != "removed":
            vacancies.append(dict(vacancy, status=status))
        shortlist = [{"vacancy_id": "OTHER", "priority": 3,
                      "notes": self.random_notes(), "archived": False,
                      "applied": False, "saved": dict(other)}]
        if state != "absent":
            shortlist.append({"vacancy_id": vacancy_id,
                              "priority": self.rng.randint(1, 5),
                              "notes": self.random_notes(),
                              "archived": state == "archived",
                              "applied": self.rng.choice([True, False]),
                              "saved": dict(vacancy)})
        applied_ids = [vacancy_id] if self.rng.choice([True, False]) else []
        return shortlist, vacancies, applied_ids, vacancy

    def check_accepted(self, data, action, priority, notes, archived):
        shortlist, vacancies, applied_ids, vacancy = data
        before = deepcopy(shortlist)
        old_applied = before[1]["applied"] if len(before) == 2 else False
        expected_entry = {
            "vacancy_id": vacancy["id"], "priority": priority,
            "notes": notes, "archived": archived,
            "applied": old_applied or vacancy["id"] in applied_ids,
            "saved": dict(vacancy)
        }
        result = update_shortlist(shortlist, action, vacancy["id"], priority,
                                  notes, vacancies, applied_ids)
        self.assertEqual(result, f"Shortlist updated ({action} {vacancy['id']})")
        self.assertEqual(shortlist, [before[0], expected_entry])

    def check_rejected(self, data, action, priority, notes, expected):
        shortlist, vacancies, applied_ids, vacancy = data
        before = deepcopy(shortlist)
        result = update_shortlist(shortlist, action, vacancy["id"], priority,
                                  notes, vacancies, applied_ids)
        self.assertEqual(result, expected)
        self.assertEqual(shortlist, before)

    # RT01: Generate valid published vacancies, priorities and notes.
    def test_RT01_random_valid_add_40_trials(self):
        for trial in range(1, self.TRIALS_PER_GROUP + 1):
            data = self.make_data()
            priority = self.rng.randint(1, 5)
            notes = self.random_notes()
            with self.subTest(trial=trial, priority=priority,
                              notes_length=len(notes)):
                self.check_accepted(data, "add", priority, notes, False)

    # RT02: Randomly select valid operations on existing shortlist entries.
    def test_RT02_random_valid_updates_40_trials(self):
        for trial in range(1, self.TRIALS_PER_GROUP + 1):
            action, state, archived = self.rng.choice([
                ("prioritise", "active", False),
                ("prioritise", "archived", True),
                ("annotate", "active", False),
                ("annotate", "archived", True),
                ("archive", "active", True),
                ("restore", "archived", False),
            ])
            data = self.make_data(state=state)
            old = data[0][1]
            priority = (self.rng.randint(1, 5) if action == "prioritise"
                        else old["priority"])
            notes = self.random_notes() if action == "annotate" else old["notes"]
            with self.subTest(trial=trial, action=action, state=state):
                self.check_accepted(data, action, priority, notes, archived)

    # RT03: Randomly sample unsupported actions and invalid vacancy/entry states.
    def test_RT03_random_invalid_operations_40_trials(self):
        cases = [
            ("add", "absent", "removed", "Error: that vacancy does not exist"),
            ("add", "absent", "closed", "Error: that vacancy is closed"),
            ("add", "absent", "draft", "Error: that vacancy is not published"),
            ("add", "active", "published",
             "Error: that vacancy is already on your shortlist"),
            ("archive", "archived", "published", "Error: that entry is already archived"),
            ("restore", "active", "published", "Error: that entry is not archived"),
            ("restore", "archived", "removed", None),
            ("annotate", "absent", "published",
             "Error: there is nothing on your shortlist to annotate"),
            ("delete", "active", "published",
             "Error: there is nothing on your shortlist to delete"),
        ]
        for trial in range(1, self.TRIALS_PER_GROUP + 1):
            action, state, status, expected = self.rng.choice(cases)
            data = self.make_data(state=state, status=status)
            if expected is None:
                expected = ("This listing has been removed, so it stays archived. "
                            f"Saved details: {data[3]['title']} at Example Ltd")
            priority = self.rng.randint(1, 5)
            notes = self.random_notes()
            with self.subTest(trial=trial, action=action, state=state,
                              status=status):
                self.check_rejected(data, action, priority, notes, expected)

    # RT04: Randomly generate priorities outside the allowed integer range.
    def test_RT04_random_invalid_priorities_40_trials(self):
        for trial in range(1, self.TRIALS_PER_GROUP + 1):
            action, state = self.rng.choice([
                ("add", "absent"), ("prioritise", "active"),
                ("annotate", "archived"), ("archive", "active"),
                ("restore", "archived"),
            ])
            data = self.make_data(state=state)
            priority = self.rng.choice([
                self.rng.randint(-100, 0), self.rng.randint(6, 100),
                self.rng.randint(1, 4) + 0.5, str(self.rng.randint(1, 5)),
                self.rng.choice([True, False]),
            ])
            with self.subTest(trial=trial, action=action, priority=priority):
                self.check_rejected(
                    data, action, priority, self.random_notes(),
                    "Error: the priority must be from 1 (highest) to 5"
                )

    # RT05: Generate random strings longer than the notes limit.
    def test_RT05_random_invalid_notes_40_trials(self):
        for trial in range(1, self.TRIALS_PER_GROUP + 1):
            action, state = self.rng.choice([
                ("add", "absent"), ("annotate", "active"),
                ("annotate", "archived"), ("prioritise", "active"),
                ("archive", "active"), ("restore", "archived"),
            ])
            data = self.make_data(state=state)
            notes = self.random_notes(201, 500)
            with self.subTest(trial=trial, action=action, notes_length=len(notes)):
                self.check_rejected(
                    data, action, self.rng.randint(1, 5), notes,
                    "Error: the notes are longer than 200 characters"
                )


if __name__ == "__main__":
    unittest.main()