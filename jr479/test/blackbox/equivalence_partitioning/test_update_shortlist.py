"""US19: black-box equivalence partitioning tests.

Representative inputs are chosen for the different expected behaviours
of the shortlist requirements. Each test starts with independent data.
"""
import unittest
from copy import deepcopy

from jobfinder.applications import update_shortlist


class TestUpdateShortlistEquivalencePartitioning(unittest.TestCase):

    def setUp(self):
        """Create fresh test data before each test."""
        self.shortlist = []
        self.vacancies = [
            {"id": "V1", "title": "Data Analyst",
             "organisation": "Example Ltd", "status": "published"},
            {"id": "V2", "title": "Developer",
             "organisation": "Example Ltd", "status": "closed"},
            {"id": "V3", "title": "Tester",
             "organisation": "Example Ltd", "status": "draft"},
        ]
        self.applied_ids = []

    def update(self, action="add", vacancy_id="V1", priority=3,
               notes="Interested"):
        """Call US19 with valid defaults unless a test changes them."""
        return update_shortlist(
            self.shortlist, action, vacancy_id, priority, notes,
            self.vacancies, self.applied_ids
        )

    def existing_entry(self, archived=False, removed=False):
        """Prepare an existing shortlist entry without using US19."""
        vacancy = dict(self.vacancies[0])
        if removed:
            vacancy["id"] = "V99"
        entry = {"vacancy_id": vacancy["id"], "priority": 3,
                 "notes": "Interested", "archived": archived,
                 "applied": False, "saved": vacancy}
        self.shortlist.append(entry)
        return entry

    def assert_rejected(self, expected_message, **inputs):
        """Check the rejection and verify no shortlist data changed."""
        before = deepcopy(self.shortlist)
        self.assertEqual(self.update(**inputs), expected_message)
        self.assertEqual(self.shortlist, before)

    # EP01: valid published vacancy, not already shortlisted.
    def test_EP01_add_valid_vacancy(self):
        self.assertEqual(self.update(), "Shortlist updated (add V1)")
        self.assertEqual(len(self.shortlist), 1)
        self.assertEqual(self.shortlist[0], {
            "vacancy_id": "V1", "priority": 3, "notes": "Interested",
            "archived": False, "applied": False,
            "saved": self.vacancies[0]
        })

    # EP02: vacancy already applied for.
    def test_EP02_add_applied_vacancy(self):
        self.applied_ids = ["V1"]
        self.assertEqual(self.update(), "Shortlist updated (add V1)")
        self.assertTrue(self.shortlist[0]["applied"])

    # EP03: vacancy ID does not exist.
    def test_EP03_missing_vacancy(self):
        self.assert_rejected("Error: that vacancy does not exist",
                             vacancy_id="V99")

    # EP04: vacancy exists but is closed.
    def test_EP04_closed_vacancy(self):
        self.assert_rejected("Error: that vacancy is closed",
                             vacancy_id="V2")

    # EP05: vacancy exists but has not been published.
    def test_EP05_unpublished_vacancy(self):
        self.assert_rejected("Error: that vacancy is not published",
                             vacancy_id="V3")

    # EP06: vacancy already belongs to the shortlist.
    def test_EP06_duplicate_vacancy(self):
        self.existing_entry()
        self.assert_rejected(
            "Error: that vacancy is already on your shortlist"
        )

    # EP07: integer priority below the permitted range.
    def test_EP07_priority_below_range(self):
        self.assert_rejected(
            "Error: the priority must be from 1 (highest) to 5",
            priority=-3
        )

    # EP08: integer priority above the permitted range.
    def test_EP08_priority_above_range(self):
        self.assert_rejected(
            "Error: the priority must be from 1 (highest) to 5",
            priority=8
        )

    # EP09: non-integer numerical priority.
    def test_EP09_decimal_priority(self):
        self.assert_rejected(
            "Error: the priority must be from 1 (highest) to 5",
            priority=2.5
        )

    # EP10: non-numerical priority (defensive input validation).
    def test_EP10_text_priority(self):
        self.assert_rejected(
            "Error: the priority must be from 1 (highest) to 5",
            priority="high"
        )

    # EP11: notes longer than the permitted length.
    def test_EP11_notes_too_long(self):
        self.assert_rejected(
            "Error: the notes are longer than 200 characters",
            notes="x" * 250
        )

    # EP12: prioritise an existing entry using a valid priority.
    def test_EP12_prioritise_existing_entry(self):
        entry = self.existing_entry()
        self.assertEqual(self.update(action="prioritise", priority=2),
                         "Shortlist updated (prioritise V1)")
        self.assertEqual(entry["priority"], 2)
        self.assertEqual(entry["notes"], "Interested")
        self.assertEqual(len(self.shortlist), 1)

    # EP13: annotate an existing entry using valid non-empty notes.
    def test_EP13_annotate_existing_entry(self):
        entry = self.existing_entry()
        self.assertEqual(self.update(action="annotate", notes="Apply soon"),
                         "Shortlist updated (annotate V1)")
        self.assertEqual(entry["notes"], "Apply soon")
        self.assertEqual(entry["priority"], 3)

    # EP14: empty notes are permitted.
    def test_EP14_clear_notes(self):
        entry = self.existing_entry()
        self.assertEqual(self.update(action="annotate", notes=""),
                         "Shortlist updated (annotate V1)")
        self.assertEqual(entry["notes"], "")

    # EP15: archive an active entry.
    def test_EP15_archive_active_entry(self):
        entry = self.existing_entry()
        self.assertEqual(self.update(action="archive"),
                         "Shortlist updated (archive V1)")
        self.assertTrue(entry["archived"])

    # EP16: attempting to archive an already archived entry.
    def test_EP16_archive_archived_entry(self):
        self.existing_entry(archived=True)
        self.assert_rejected("Error: that entry is already archived",
                             action="archive")

    # EP17: restore an archived entry with a live vacancy.
    def test_EP17_restore_archived_entry(self):
        entry = self.existing_entry(archived=True)
        self.assertEqual(self.update(action="restore"),
                         "Shortlist updated (restore V1)")
        self.assertFalse(entry["archived"])

    # EP18: attempting to restore an active entry.
    def test_EP18_restore_active_entry(self):
        self.existing_entry()
        self.assert_rejected("Error: that entry is not archived",
                             action="restore")

    # EP19: archived entry for a vacancy removed by its employer.
    def test_EP19_restore_removed_vacancy(self):
        self.existing_entry(archived=True, removed=True)
        self.assert_rejected(
            "This listing has been removed, so it stays archived. "
            "Saved details: Data Analyst at Example Ltd",
            action="restore", vacancy_id="V99"
        )

    # EP20: a change is requested for an entry that does not exist.
    def test_EP20_annotate_missing_entry(self):
        self.assert_rejected(
            "Error: there is nothing on your shortlist to annotate",
            action="annotate"
        )

    # EP21: action is outside the supported set.
    def test_EP21_unsupported_action(self):
        self.existing_entry()
        self.assert_rejected(
            "Error: there is nothing on your shortlist to delete",
            action="delete"
        )


if __name__ == "__main__":
    unittest.main()
