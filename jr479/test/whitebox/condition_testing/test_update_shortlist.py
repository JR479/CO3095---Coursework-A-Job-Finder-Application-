"""US19 white-box condition testing.

Test selection is based on the individual Boolean conditions of
update_shortlist, including short-circuit evaluation of and/or.
D1-D11 identify the eleven if statements in source order.
Each test checks the return value and resulting shortlist state.
"""
import unittest
from copy import deepcopy

from jobfinder.applications import update_shortlist


class TestUpdateShortlistConditionTesting(unittest.TestCase):

    def setUp(self):
        self.vacancy = {"id": "V1", "title": "Data Analyst",
                        "organisation": "Example Ltd", "status": "published"}
        self.vacancies = [dict(self.vacancy)]
        other = {"id": "V2", "title": "Tester",
                 "organisation": "Example Ltd", "status": "published"}
        self.shortlist = [{"vacancy_id": "V2", "priority": 2,
                           "notes": "Other job", "archived": False,
                           "applied": False, "saved": other}]
        self.applied_ids = []

    def existing(self, archived=False):
        self.shortlist.append({"vacancy_id": "V1", "priority": 3,
                               "notes": "Interested", "archived": archived,
                               "applied": False, "saved": dict(self.vacancy)})

    def update(self, action="add", priority=3, notes="Interested"):
        return update_shortlist(self.shortlist, action, "V1", priority,
                                notes, self.vacancies, self.applied_ids)

    def reject(self, expected, **inputs):
        before = deepcopy(self.shortlist)
        self.assertEqual(self.update(**inputs), expected)
        self.assertEqual(self.shortlist, before)

    def accept(self, action, archived, applied, priority=3, notes="Interested"):
        other = deepcopy(self.shortlist[0])
        self.assertEqual(self.update(action, priority, notes),
                         f"Shortlist updated ({action} V1)")
        self.assertEqual(self.shortlist, [
            other,
            {"vacancy_id": "V1", "priority": priority, "notes": notes,
             "archived": archived, "applied": applied,
             "saved": dict(self.vacancy)}
        ])

    # D1-D4: add=True; missing, closed, unpublished and duplicate=False.
    # D5/D6: all validation atoms False. D11: applied=False.
    def test_CT01_valid_add(self):
        self.accept("add", archived=False, applied=False)

    # D1: add=True and vacancy is None=True.
    def test_CT02_missing_vacancy(self):
        self.vacancies.clear()
        self.reject("Error: that vacancy does not exist")

    # D2: add=True and status == closed=True.
    def test_CT03_closed_vacancy(self):
        self.vacancies[0]["status"] = "closed"
        self.reject("Error: that vacancy is closed")

    # D3: add=True and status != published=True (D2 is False).
    def test_CT04_unpublished_vacancy(self):
        self.vacancies[0]["status"] = "draft"
        self.reject("Error: that vacancy is not published")

    # D4: add=True and existing is not None=True.
    def test_CT05_duplicate_entry(self):
        self.existing()
        self.reject("Error: that vacancy is already on your shortlist")

    # D5: type(priority) is not int=True; later OR atoms skipped.
    def test_CT06_invalid_priority_type(self):
        self.reject("Error: the priority must be from 1 (highest) to 5",
                    priority="high")

    # D5: incorrect type=False; priority < 1=True; last atom skipped.
    def test_CT07_priority_too_low(self):
        self.reject("Error: the priority must be from 1 (highest) to 5",
                    priority=0)

    # D5: incorrect type=False; priority < 1=False; priority > 5=True.
    def test_CT08_priority_too_high(self):
        self.reject("Error: the priority must be from 1 (highest) to 5",
                    priority=6)

    # D6: len(notes) > MAX_NOTES_LENGTH=True.
    def test_CT09_notes_too_long(self):
        self.reject("Error: the notes are longer than 200 characters",
                    notes="x" * 201)

    # D7: archive=True; existing is not None=False; archived skipped.
    # D10: entry is None=True.
    def test_CT10_archive_missing_entry(self):
        self.reject("Error: there is nothing on your shortlist to archive",
                    action="archive")

    # D7: all three AND atoms=True.
    def test_CT11_archive_already_archived(self):
        self.existing(archived=True)
        self.reject("Error: that entry is already archived", action="archive")

    # D7: archive=True; existing present=True; archived=False.
    # D11: vacancy_id in applied_ids=True.
    def test_CT12_archive_active_applied_entry(self):
        self.existing()
        self.applied_ids = ["V1"]
        self.accept("archive", archived=True, applied=True)

    # D8/D9: restore=True; existing is not None=False.
    def test_CT13_restore_missing_entry(self):
        self.reject("Error: there is nothing on your shortlist to restore",
                    action="restore")

    # D8: all three AND atoms=True, including not existing["archived"].
    def test_CT14_restore_active_entry(self):
        self.existing()
        self.reject("Error: that entry is not archived", action="restore")

    # D8: last atom=False; D9: all three AND atoms=True.
    def test_CT15_restore_removed_listing(self):
        self.existing(archived=True)
        self.vacancies.clear()
        self.reject("This listing has been removed, so it stays archived. "
                    "Saved details: Data Analyst at Example Ltd",
                    action="restore")

    # D9: restore=True; existing present=True; vacancy is None=False.
    def test_CT16_restore_live_listing(self):
        self.existing(archived=True)
        self.accept("restore", archived=False, applied=False)

    # _entry_for: action is neither add nor a recognised update.
    # D10: no entry returned even though the vacancy is shortlisted.
    def test_CT17_unsupported_action(self):
        self.existing()
        self.reject("Error: there is nothing on your shortlist to delete",
                    action="delete")


if __name__ == "__main__":
    unittest.main()
