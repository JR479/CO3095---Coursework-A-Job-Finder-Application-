
import unittest
from copy import deepcopy
from itertools import product

from jobfinder.applications import update_shortlist

ACTIONS = ("add", "prioritise", "annotate", "archive", "restore", "delete")
VACANCY_STATES = ("published", "missing", "closed", "draft")
ENTRY_STATES = ("absent", "active", "archived")
PRIORITIES = (3, 0, 6, "high")
NOTE_LENGTHS = (10, 201)
APPLIED_STATES = (False, True)


def predicates(a, v, e, p, n, m):
    """Symbolic decision model evaluated on a candidate assignment.

    Values at unreachable decisions are not used as constraints.
    The earlier path conditions guard later decisions.
    """
    return (
        a == "add" and v == "missing",                 # P1
        a == "add" and v == "closed",                  # P2
        a == "add" and v != "published",               # P3
        a == "add" and e != "absent",                  # P4
        type(p) is not int or p < 1 or p > 5,          # P5
        n > 200,                                      # P6
        a == "archive" and e == "archived",            # P7
        a == "restore" and e == "active",              # P8
        a == "restore" and e != "absent" and v == "missing",  # P9
        a not in ACTIONS[:-1] or (a != "add" and e == "absent"),  # P10
        m,                                            # P11
    )


def solve_path(pc, fixed=None):
    """Find one concrete assignment satisfying a path-condition prefix."""
    fixed = fixed or {}
    for values in product(ACTIONS, VACANCY_STATES, ENTRY_STATES,
                          PRIORITIES, NOTE_LENGTHS, APPLIED_STATES):
        assignment = dict(zip(("a", "v", "e", "p", "n", "m"), values))
        if any(assignment[key] != value for key, value in fixed.items()):
            continue
        if predicates(*values)[:len(pc)] == pc:
            return values
    return None


def error_path(number):
    """L1-L10: all preceding decisions False, then decision number True."""
    return (False,) * (number - 1) + (True,)


def success_path(applied):
    """L11/L12: pass all ten guards, then take either P11 outcome."""
    return (False,) * 10 + (applied,)


def make_data(v, e, m):
    vacancy = {"id": "V1", "title": "Data Analyst",
               "organisation": "Example Ltd", "status": "published"}
    other = {"id": "V2", "title": "Tester",
             "organisation": "Example Ltd", "status": "published"}
    vacancies = [dict(other)]
    if v != "missing":
        vacancies.append(dict(vacancy, status=v))

    shortlist = [{"vacancy_id": "V2", "priority": 2,
                  "notes": "Other role", "archived": False,
                  "applied": False, "saved": dict(other)}]
    if e != "absent":
        shortlist.append({"vacancy_id": "V1", "priority": 3,
                          "notes": "Interested", "archived": e == "archived",
                          "applied": False, "saved": dict(vacancy)})
    return shortlist, vacancies, ["V1"] if m else [], vacancy


class TestUpdateShortlistSymbolicExecution(unittest.TestCase):

    def run_path(self, pc, expected, fixed=None, final_flags=None):
        values = solve_path(pc, fixed)
        self.assertIsNotNone(values, f"No solution for {pc}, {fixed}")
        self.assertEqual(predicates(*values)[:len(pc)], pc)

        a, v, e, p, n, m = values
        shortlist, vacancies, applied_ids, vacancy = make_data(v, e, m)
        before = deepcopy(shortlist)
        notes = "x" * n
        message = update_shortlist(shortlist, a, "V1", p, notes,
                                   vacancies, applied_ids)
        self.assertEqual(message, expected)

        if final_flags is None:
            self.assertEqual(shortlist, before)
        else:
            archived, applied = final_flags
            self.assertEqual(shortlist, [
                before[0],
                {"vacancy_id": "V1", "priority": p, "notes": notes,
                 "archived": archived, "applied": applied,
                 "saved": vacancy}
            ])

    def test_SE01_L1_missing_vacancy(self):
        self.run_path(error_path(1), "Error: that vacancy does not exist")

    def test_SE02_L2_closed_vacancy(self):
        self.run_path(error_path(2), "Error: that vacancy is closed")

    def test_SE03_L3_unpublished_vacancy(self):
        self.run_path(error_path(3), "Error: that vacancy is not published")

    def test_SE04_L4_duplicate_entry(self):
        self.run_path(error_path(4),
                      "Error: that vacancy is already on your shortlist")

    def test_SE05_L5_invalid_priority(self):
        self.run_path(error_path(5),
                      "Error: the priority must be from 1 (highest) to 5")

    def test_SE06_L6_invalid_notes(self):
        self.run_path(error_path(6),
                      "Error: the notes are longer than 200 characters")

    def test_SE07_L7_already_archived(self):
        self.run_path(error_path(7),
                      "Error: that entry is already archived")

    def test_SE08_L8_not_archived(self):
        self.run_path(error_path(8),
                      "Error: that entry is not archived")

    def test_SE09_L9_removed_listing(self):
        self.run_path(error_path(9),
                      "This listing has been removed, so it stays archived. "
                      "Saved details: Data Analyst at Example Ltd")

    def test_SE10_L10_no_entry_unsupported_action(self):
        self.run_path(error_path(10),
                      "Error: there is nothing on your shortlist to delete",
                      fixed={"a": "delete", "e": "active"})

    def test_SE11_L11_add_not_applied(self):
        self.run_path(success_path(False), "Shortlist updated (add V1)",
                      fixed={"a": "add"}, final_flags=(False, False))

    def test_SE12_L12_add_applied(self):
        self.run_path(success_path(True), "Shortlist updated (add V1)",
                      fixed={"a": "add"}, final_flags=(False, True))

    # Refine the main paths to cover distinct helper decisions.
    def test_SE13_L11_prioritise_existing(self):
        self.run_path(success_path(False),
                      "Shortlist updated (prioritise V1)",
                      fixed={"a": "prioritise", "e": "active",
                             "v": "published"},
                      final_flags=(False, False))

    def test_SE14_L11_annotate_archived(self):
        self.run_path(success_path(False), "Shortlist updated (annotate V1)",
                      fixed={"a": "annotate", "e": "archived",
                             "v": "published"},
                      final_flags=(True, False))

    def test_SE15_L11_archive_active(self):
        self.run_path(success_path(False), "Shortlist updated (archive V1)",
                      fixed={"a": "archive", "e": "active",
                             "v": "published"},
                      final_flags=(True, False))

    def test_SE16_L12_restore_archived_applied(self):
        self.run_path(success_path(True), "Shortlist updated (restore V1)",
                      fixed={"a": "restore", "e": "archived",
                             "v": "published"},
                      final_flags=(False, True))

    def test_SE17_L10_supported_action_missing_entry(self):
        self.run_path(error_path(10),
                      "Error: there is nothing on your shortlist to annotate",
                      fixed={"a": "annotate", "e": "absent"})


if __name__ == "__main__":
    unittest.main()
