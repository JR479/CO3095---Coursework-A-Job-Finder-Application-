"""BLACK-BOX TEST: CATEGORY PARTITION for US04 resolve_sign_out.
Technique: category partition. The categories, choices and constraints
are in resolve_sign_out_spec.txt. TSLgenerator turned them into 12 test
frames (resolve_sign_out_frames.tsl). Each test below is one frame,
named by its Test Case number. Constraints used: [error], [single],
[property], [if]."""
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


class TestSignOutCategoryPartition(unittest.TestCase):

    def check_refused(self, message, action="save", session=None,
                      record=None, saves=True):
        """The message is right, and nothing at all was changed."""
        session = make_session() if session is None else session
        record = make_record() if record is None else record
        before = copy.deepcopy((session, record))
        self.assertEqual(sign_out(session, action, record, saves), message)
        self.assertEqual((session, record), before)

    # Frames 1 to 8: [error] and [single] choices, one frame each
    def test_frame_01_nobody_signed_in(self):
        self.check_refused(NOBODY, session=dict(SIGNED_OUT))

    def test_frame_02_no_unsaved_work(self):
        session = {"email": SAM, "role": "seeker", "pending": {}}
        self.assertEqual(sign_out(session, "", {}), PLAIN)
        self.assertEqual(session, SIGNED_OUT)

    def test_frame_03_action_not_one_of_the_three(self):
        self.check_refused(CHOOSE, action="logout")

    def test_frame_04_record_no_longer_exists(self):
        self.check_refused(GONE, record={})

    def test_frame_05_no_changed_fields(self):
        self.check_refused(BLANK, session=make_session({}))

    def test_frame_06_blank_value(self):
        self.check_refused(BLANK, session=make_session({"headline": " "}))

    def test_frame_07_record_changed_since_editing_began(self):
        self.check_refused(CHANGED, record=make_record(revision=5))

    def test_frame_08_save_fails(self):
        self.check_refused(NOT_SAVED, saves=False)

    # Frames 9 and 10: save, with [if Saving] choices
    def test_frame_09_save_one_field(self):
        session, record = make_session(), make_record()
        self.assertEqual(sign_out(session, "save", record), SAVED)
        self.assertEqual(session, SIGNED_OUT)
        self.assertEqual(record["headline"], "New headline")
        self.assertEqual(record["revision"], 5)

    def test_frame_10_save_several_fields(self):
        session = make_session({"headline": "New", "phone": "07700900999"})
        record = make_record()
        self.assertEqual(sign_out(session, "save", record), SAVED)
        self.assertEqual(session, SIGNED_OUT)
        self.assertEqual((record["headline"], record["phone"]),
                         ("New", "07700900999"))

    # Frames 11 and 12: the [if Saving] categories do not apply
    def test_frame_11_discard(self):
        session, record = make_session(), make_record()
        self.assertEqual(sign_out(session, "discard", record), DISCARDED)
        self.assertEqual(session, SIGNED_OUT)
        self.assertEqual(record, make_record())

    def test_frame_12_cancel(self):
        self.check_refused(CANCELLED, action="cancel")


if __name__ == "__main__":
    unittest.main()
