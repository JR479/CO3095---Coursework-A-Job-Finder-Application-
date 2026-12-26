"""US19: black-box category partitioning.

Each test frame combines choices from these categories:
action, listing status, existing shortlist entry, application status,
priority validity and notes validity. Only meaningful combinations are
selected; rejected frames isolate one invalid choice where possible.
"""
import unittest
from copy import deepcopy

from jobfinder.applications import update_shortlist


class TestUpdateShortlistCategoryPartitioning(unittest.TestCase):

    def check_frame(self, action, *, listing="published", entry="absent",
                    applied_before=False, applied_now=False, priority=3,
                    notes="Interested", expected_flags=None, error=None):
        """Build a test frame and check its expected result and state."""
        vacancy = {"id": "V1", "title": "Data Analyst",
                   "organisation": "Example Ltd", "status": "published"}
        other = {"id": "V2", "title": "Tester",
                 "organisation": "Example Ltd", "status": "published"}
        vacancies = [dict(other)]
        if listing != "removed":
            vacancies.append(dict(vacancy, status=listing))

        # Keep an unrelated entry to check that updates affect only V1.
        shortlist = [{"vacancy_id": "V2", "priority": 2,
                      "notes": "Other role", "archived": False,
                      "applied": False, "saved": dict(other)}]
        if entry != "absent":
            shortlist.append({"vacancy_id": "V1", "priority": 3,
                              "notes": "Interested",
                              "archived": entry == "archived",
                              "applied": applied_before,
                              "saved": dict(vacancy)})

        applied_ids = ["V1"] if applied_now else []
        before = deepcopy(shortlist)
        result = update_shortlist(shortlist, action, "V1", priority, notes,
                                  vacancies, applied_ids)

        if error is not None:
            self.assertEqual(result, error)
            self.assertEqual(shortlist, before)
        else:
            archived, applied = expected_flags
            saved = dict(vacancy, status=listing) if entry == "absent" else vacancy
            expected = {"vacancy_id": "V1", "priority": priority,
                        "notes": notes, "archived": archived,
                        "applied": applied, "saved": saved}
            self.assertEqual(result, "Shortlist updated (" + action + " V1)")
            self.assertEqual(shortlist, [before[0], expected])

    # New listing, valid priority and notes, no submitted application.
    def test_CP01_add_published_not_applied(self):
        self.check_frame("add", priority=2, notes="Apply this week",
                         expected_flags=(False, False))

    # New listing, empty notes, submitted application.
    def test_CP02_add_published_applied(self):
        self.check_frame("add", applied_now=True, priority=4, notes="",
                         expected_flags=(False, True))

    # Adding is not possible when a listing has been removed.
    def test_CP03_add_removed_listing(self):
        self.check_frame("add", listing="removed",
                         error="Error: that vacancy does not exist")

    # A closed vacancy cannot be added, even when already applied for.
    def test_CP04_add_closed_applied(self):
        self.check_frame("add", listing="closed", applied_now=True, notes="",
                         error="Error: that vacancy is closed")

    # An unpublished listing is not available for adding.
    def test_CP05_add_draft(self):
        self.check_frame("add", listing="draft", priority=4,
                         error="Error: that vacancy is not published")

    # An archived entry already exists; adding would duplicate it.
    def test_CP06_add_existing_archived(self):
        self.check_frame("add", entry="archived", priority=2, notes="",
                         error="Error: that vacancy is already on your shortlist")

    # Changing priority also records an application since the entry was saved.
    def test_CP07_prioritise_active_applied(self):
        self.check_frame("prioritise", entry="active", applied_now=True,
                         priority=2, expected_flags=(False, True))

    # Clear notes on an archived entry without losing its applied flag.
    def test_CP08_annotate_archived_previously_applied(self):
        self.check_frame("annotate", entry="archived", applied_before=True,
                         notes="", expected_flags=(True, True))

    # A valid existing entry must not change if the proposed notes are too long.
    def test_CP09_annotate_active_invalid_notes(self):
        self.check_frame("annotate", entry="active", applied_now=True,
                         notes="x" * 250,
                         error="Error: the notes are longer than 200 characters")

    # A priority of the wrong type cannot be stored.
    def test_CP10_prioritise_active_invalid_type(self):
        self.check_frame("prioritise", entry="active", priority=2.5,
                         error="Error: the priority must be from 1 (highest) to 5")

    # An active entry can be archived while preserving application history.
    def test_CP11_archive_active_previously_applied(self):
        self.check_frame("archive", entry="active", applied_before=True,
                         expected_flags=(True, True))

    # Already archived entries cannot be archived again.
    def test_CP12_archive_already_archived(self):
        self.check_frame("archive", entry="archived", applied_now=True,
                         error="Error: that entry is already archived")

    # Restore a live archived listing and mark the new application.
    def test_CP13_restore_archived_live_applied(self):
        self.check_frame("restore", entry="archived", applied_now=True,
                         expected_flags=(False, True))

    # An active entry cannot be restored.
    def test_CP14_restore_already_active(self):
        self.check_frame("restore", entry="active",
                         error="Error: that entry is not archived")

    # A removed listing stays archived and reports its saved details.
    def test_CP15_restore_archived_removed(self):
        self.check_frame("restore", entry="archived", listing="removed",
                         error="This listing has been removed, so it stays "
                         "archived. Saved details: Data Analyst at Example Ltd")

    # A live vacancy that has not been shortlisted cannot be annotated.
    def test_CP16_annotate_absent_entry(self):
        self.check_frame("annotate", notes="New note",
                         error="Error: there is nothing on your shortlist to annotate")

    # Valid listing and notes cannot compensate for an out-of-range priority.
    def test_CP17_add_invalid_priority(self):
        self.check_frame("add", priority=7, notes="",
                         error="Error: the priority must be from 1 (highest) to 5")

    # An unsupported action cannot change a valid existing shortlist entry.
    def test_CP18_unsupported_action(self):
        self.check_frame("delete", entry="active",
                         error="Error: there is nothing on your shortlist to delete")


if __name__ == "__main__":
    unittest.main()
