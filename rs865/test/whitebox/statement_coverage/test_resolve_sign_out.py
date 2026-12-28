"""WHITE-BOX TEST: STATEMENT COVERAGE for US04 resolve_sign_out.
Technique: statement coverage. Every statement must run at least once.
Each `return` line sits behind its own `if`, so each needs its own test.
Tool: python -m coverage run"""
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


class TestSignOutStatementCoverage(unittest.TestCase):

    def check_refused(self, message, action="save", session=None,
                      record=None, saves=True):
        """The message is right, and nothing at all was changed."""
        session = make_session() if session is None else session
        record = make_record() if record is None else record
        before = copy.deepcopy((session, record))
        self.assertEqual(sign_out(session, action, record, saves), message)
        self.assertEqual((session, record), before)

    # Statements that only run on a good save: backup, update the
    # record, raise the revision, end the session, last return.
    def test_stmt_save(self):
        session, record = make_session(), make_record()
        self.assertEqual(sign_out(session, "save", record), SAVED)
        self.assertEqual(record["headline"], "New headline")
        self.assertEqual(record["revision"], 5)
        self.assertEqual(session, SIGNED_OUT)

    # Return in decision 1.
    def test_stmt_nobody_signed_in(self):
        self.check_refused(NOBODY, session=dict(SIGNED_OUT))

    # End the session and return in decision 2.
    def test_stmt_nothing_unsaved(self):
        session = {"email": SAM, "role": "seeker", "pending": {}}
        self.assertEqual(sign_out(session, "", {}), PLAIN)
        self.assertEqual(session, SIGNED_OUT)

    # Return in decision 3.
    def test_stmt_unknown_action(self):
        self.check_refused(CHOOSE, action="logout")

    # Return in decision 4.
    def test_stmt_cancel(self):
        self.check_refused(CANCELLED, action="cancel")

    # End the session and return in decision 5.
    def test_stmt_discard(self):
        session = make_session()
        self.assertEqual(sign_out(session, "discard", make_record()),
                         DISCARDED)
        self.assertEqual(session, SIGNED_OUT)

    # Return in decision 6.
    def test_stmt_record_missing(self):
        self.check_refused(GONE, record={})

    # Return in decision 7, and the first return in _valid_changes.
    def test_stmt_no_changed_fields(self):
        self.check_refused(BLANK, session=make_session({}))

    # The return inside the loop in _valid_changes.
    def test_stmt_blank_value(self):
        self.check_refused(BLANK, session=make_session({"headline": ""}))

    # Return in decision 8.
    def test_stmt_record_changed(self):
        self.check_refused(CHANGED, record=make_record(revision=5))

    # The restore call and the return in decision 9.
    def test_stmt_save_fails_and_restores(self):
        self.check_refused(NOT_SAVED, saves=False)


if __name__ == "__main__":
    unittest.main()
