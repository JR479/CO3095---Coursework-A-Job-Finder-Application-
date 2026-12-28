"""WHITE-BOX TEST: CONDITION TESTING for US04 resolve_sign_out.
Technique: condition testing. Every condition must be True at least once
and False at least once.
Conditions in resolve_sign_out (jobfinder/accounts.py):
    C1  session email == ""
    C2  not pending
    C3  action not in ["save", "discard", "cancel"]
        (False is tested three times, once for each word)
    C4  action == "cancel"
    C5  action == "discard"
    C6  not saved_record
    C7  not _valid_changes(changes)
    C8  record revision != pending revision (True below and above)
    C9  not save_record(...)
Conditions in the helper _valid_changes:
    H1  len(changes) == 0
    H2  value without spaces == ""
No decision joins conditions with `and` or `or`, so each decision is a
single condition."""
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


class TestSignOutConditions(unittest.TestCase):

    def check_refused(self, message, action="save", session=None,
                      record=None, saves=True):
        """The message is right, and nothing at all was changed."""
        session = make_session() if session is None else session
        record = make_record() if record is None else record
        before = copy.deepcopy((session, record))
        self.assertEqual(sign_out(session, action, record, saves), message)
        self.assertEqual((session, record), before)

    def check_saved(self, session=None, record=None):
        """A good save: every condition from C1 to C9 is False."""
        session = make_session() if session is None else session
        record = make_record() if record is None else record
        self.assertEqual(sign_out(session, "save", record), SAVED)
        self.assertEqual(session, SIGNED_OUT)

    def test_c1_true_nobody_signed_in(self):
        self.check_refused(NOBODY, session=make_session(email=""))

    def test_c1_to_c9_false_good_save(self):
        self.check_saved()

    def test_c2_true_nothing_unsaved(self):
        session = {"email": SAM, "role": "seeker", "pending": {}}
        self.assertEqual(sign_out(session, "save", make_record()), PLAIN)

    def test_c3_true_unknown_action(self):
        self.check_refused(CHOOSE, action="logout")

    def test_c3_false_save(self):
        self.assertEqual(sign_out(make_session(), "save", make_record()),
                         SAVED)

    def test_c3_false_discard_c4_false_c5_true(self):
        self.assertEqual(sign_out(make_session(), "discard", make_record()),
                         DISCARDED)

    def test_c3_false_cancel_c4_true(self):
        self.check_refused(CANCELLED, action="cancel")

    def test_c6_true_no_record(self):
        self.check_refused(GONE, record={})

    def test_c7_true_h1_true_no_changes(self):
        self.check_refused(BLANK, session=make_session({}))

    def test_c7_true_h2_true_empty_value(self):
        self.check_refused(BLANK, session=make_session({"headline": ""}))

    def test_c7_true_h2_true_only_spaces(self):
        self.check_refused(BLANK, session=make_session({"headline": "  "}))

    def test_c7_false_h1_false_h2_false(self):
        self.check_saved(session=make_session({"headline": " New "}))

    def test_c8_true_stored_revision_is_higher(self):
        self.check_refused(CHANGED, record=make_record(revision=5))

    def test_c8_true_stored_revision_is_lower(self):
        self.check_refused(CHANGED, record=make_record(revision=3))

    def test_c9_true_save_fails(self):
        self.check_refused(NOT_SAVED, saves=False)


if __name__ == "__main__":
    unittest.main()
