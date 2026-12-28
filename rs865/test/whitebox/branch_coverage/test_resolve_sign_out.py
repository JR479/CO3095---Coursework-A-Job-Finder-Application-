"""WHITE-BOX TEST: BRANCH COVERAGE for US04 resolve_sign_out.
Technique: branch coverage. Every branch must be run at least once. Each
`if` has two branches: True and False (the function carries on).
9 decisions give 18 branches, and 10 tests cover them (decision numbers
match the comments in jobfinder/accounts.py):
    test_branch_all_decisions_false   False of 1 to 9 (a good save)
    test_branch_1_true ... 9_true     True of decisions 1 to 9
Two more tests cover the branches of the helper _valid_changes.
Tool: python -m coverage run --branch"""
import copy
import unittest
from unittest import mock

from jobfinder import accounts

SAM = "sam@example.com"
NOBODY = "You are not signed in"
PLAIN = "Signed out"
CHOOSE = "Error: choose save, discard or cancel"
CANCELLED = "Sign-out cancelled. Your unsaved changes are still open"
DISCARDED = "Signed out. Your unsaved changes were discarded"
GONE = "Error: the record you were editing no longer exists"
BLANK = "Error: your unsaved changes include a blank value"
CHANGED = "Error: the record was changed after you started editing"
NOT_SAVED = "Error: your changes could not be saved. Still signed in"
SAVED = "Your changes were saved and you are signed out"
SIGNED_OUT = {"email": "", "role": "", "pending": {}}


def make_record(revision=4):
    """The stored profile that the unsaved changes belong to."""
    return {"id": "P1", "name": "Sam", "headline": "Old headline",
            "phone": "07700900123", "revision": revision}


def make_session(changes=None, revision=4, email=SAM):
    """A signed-in session with unsaved changes (a new headline)."""
    if changes is None:
        changes = {"headline": "New headline"}
    return {"email": email, "role": "seeker",
            "pending": {"collection": "profiles", "changes": changes,
                        "revision": revision}}


def sign_out(session, action, record, saves=True):
    """Call the function without writing to the real data file."""
    with mock.patch("jobfinder.accounts.save_record",
                    return_value=saves):
        return accounts.resolve_sign_out(session, action, record)


class TestSignOutBranchCoverage(unittest.TestCase):

    def check_refused(self, message, action="save", session=None,
                      record=None, saves=True):
        """The message is right, and nothing at all was changed."""
        session = make_session() if session is None else session
        record = make_record() if record is None else record
        before = copy.deepcopy((session, record))
        self.assertEqual(sign_out(session, action, record, saves), message)
        self.assertEqual((session, record), before)

    def test_branch_all_decisions_false(self):
        session, record = make_session(), make_record()
        self.assertEqual(sign_out(session, "save", record), SAVED)
        self.assertEqual(session, SIGNED_OUT)
        self.assertEqual(record["headline"], "New headline")

    def test_branch_1_true(self):
        self.check_refused(NOBODY, session=dict(SIGNED_OUT))

    def test_branch_2_true(self):
        session = {"email": SAM, "role": "seeker", "pending": {}}
        self.assertEqual(sign_out(session, "save", make_record()), PLAIN)
        self.assertEqual(session, SIGNED_OUT)

    def test_branch_3_true(self):
        self.check_refused(CHOOSE, action="logout")

    def test_branch_4_true(self):
        self.check_refused(CANCELLED, action="cancel")

    def test_branch_5_true(self):
        session, record = make_session(), make_record()
        self.assertEqual(sign_out(session, "discard", record), DISCARDED)
        self.assertEqual(session, SIGNED_OUT)
        self.assertEqual(record, make_record())

    def test_branch_6_true(self):
        self.check_refused(GONE, record={})

    def test_branch_7_true(self):
        self.check_refused(BLANK, session=make_session({"headline": ""}))

    def test_branch_8_true(self):
        self.check_refused(CHANGED, record=make_record(revision=5))

    def test_branch_9_true(self):
        self.check_refused(NOT_SAVED, saves=False)

    # Helper _valid_changes
    def test_branch_helper_no_changes_true(self):
        self.check_refused(BLANK, session=make_session({}))

    def test_branch_helper_blank_value_false_then_true(self):
        self.check_refused(BLANK, session=make_session(
            {"headline": "New", "phone": " "}))


if __name__ == "__main__":
    unittest.main()
