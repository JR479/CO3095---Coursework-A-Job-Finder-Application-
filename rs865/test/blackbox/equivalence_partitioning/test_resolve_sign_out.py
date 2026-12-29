"""BLACK-BOX TEST: EQUIVALENCE PARTITIONING for US04 resolve_sign_out.
Technique: equivalence partitioning. Inputs are split into
classes that the function treats the same. One test per class, and only
one input is invalid at a time. V = valid class, I = invalid class."""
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


class TestSignOutValidClasses(unittest.TestCase):

    def test_V1_no_unsaved_work(self):
        session = {"email": SAM, "role": "seeker", "pending": {}}
        self.assertEqual(sign_out(session, "", {}), PLAIN)
        self.assertEqual(session, SIGNED_OUT)

    def test_V2_save(self):
        session, record = make_session(), make_record()
        self.assertEqual(sign_out(session, "save", record), SAVED)
        self.assertEqual(session, SIGNED_OUT)
        self.assertEqual(record["headline"], "New headline")
        self.assertEqual(record["revision"], 5)

    def test_V3_discard(self):
        session, record = make_session(), make_record()
        self.assertEqual(sign_out(session, "discard", record), DISCARDED)
        self.assertEqual(session, SIGNED_OUT)
        self.assertEqual(record, make_record())

    def test_V4_cancel(self):
        session, record = make_session(), make_record()
        self.assertEqual(sign_out(session, "cancel", record), CANCELLED)
        self.assertEqual(session, make_session())
        self.assertEqual(record, make_record())

    def test_V5_save_several_fields(self):
        session = make_session({"headline": "New", "phone": "07700900999"})
        record = make_record()
        self.assertEqual(sign_out(session, "save", record), SAVED)
        self.assertEqual(record["headline"], "New")
        self.assertEqual(record["phone"], "07700900999")
        self.assertEqual(record["name"], "Sam")


class TestSignOutInvalidClasses(unittest.TestCase):

    def check_refused(self, message, action="save", session=None,
                      record=None, saves=True):
        """The message is right, and nothing at all was changed."""
        session = make_session() if session is None else session
        record = make_record() if record is None else record
        before = copy.deepcopy((session, record))
        self.assertEqual(sign_out(session, action, record, saves), message)
        self.assertEqual((session, record), before)

    def test_I1_nobody_signed_in(self):
        self.check_refused(NOBODY, session=dict(SIGNED_OUT))

    def test_I2_action_not_one_of_the_three(self):
        self.check_refused(CHOOSE, action="logout")

    def test_I3_action_empty(self):
        self.check_refused(CHOOSE, action="")

    def test_I4_record_no_longer_exists(self):
        self.check_refused(GONE, record={})

    def test_I5_no_changed_fields(self):
        self.check_refused(BLANK, session=make_session({}))

    def test_I6_blank_value(self):
        self.check_refused(BLANK, session=make_session({"headline": ""}))

    def test_I7_value_of_spaces_only(self):
        self.check_refused(BLANK, session=make_session({"headline": "   "}))

    def test_I8_one_good_and_one_blank_value(self):
        self.check_refused(BLANK, session=make_session(
            {"headline": "New", "phone": ""}))

    def test_I9_record_changed_since_editing_began(self):
        self.check_refused(CHANGED, record=make_record(revision=5))

    def test_I10_save_fails(self):
        self.check_refused(NOT_SAVED, saves=False)


class TestSignOutWhichMessageWins(unittest.TestCase):
    """Two invalid classes at once: the earlier check answers."""

    def check_refused(self, message, action="save", session=None,
                      record=None, saves=True):
        """The message is right, and nothing at all was changed."""
        session = make_session() if session is None else session
        record = make_record() if record is None else record
        before = copy.deepcopy((session, record))
        self.assertEqual(sign_out(session, action, record, saves), message)
        self.assertEqual((session, record), before)

    def test_nobody_signed_in_before_bad_action(self):
        self.check_refused(NOBODY, action="logout",
                           session=make_session(email=""))

    def test_bad_action_before_missing_record(self):
        self.check_refused(CHOOSE, action="logout", record={})

    def test_missing_record_before_blank_value(self):
        self.check_refused(GONE, session=make_session({}), record={})

    def test_blank_value_before_changed_record(self):
        self.check_refused(BLANK, session=make_session({"headline": ""}),
                           record=make_record(revision=5))

    def test_changed_record_before_failed_save(self):
        self.check_refused(CHANGED, record=make_record(revision=5),
                           saves=False)

    def test_discard_works_when_the_record_is_missing(self):
        session = make_session()
        self.assertEqual(sign_out(session, "discard", {}), DISCARDED)


if __name__ == "__main__":
    unittest.main()
