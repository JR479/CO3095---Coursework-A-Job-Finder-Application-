"""BLACK-BOX TEST: BOUNDARY VALUE ANALYSIS for US04 resolve_sign_out.
Technique: boundary value analysis. Tests sit just below, on
and just above each edge: the revision number, the number of changed
fields, the length of a value and of the email, and action words that
are one letter away from a real one. B = boundary."""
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
BLANK = "Error: your unsaved changes include a blank value"
CHANGED = "Error: the record was changed after you started editing"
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


class TestSignOutBoundaries(unittest.TestCase):

    def check_refused(self, message, action="save", session=None,
                      record=None, saves=True):
        """The message is right, and nothing at all was changed."""
        session = make_session() if session is None else session
        record = make_record() if record is None else record
        before = copy.deepcopy((session, record))
        self.assertEqual(sign_out(session, action, record, saves), message)
        self.assertEqual((session, record), before)

    def check_saved(self, session, record):
        self.assertEqual(sign_out(session, "save", record), SAVED)
        self.assertEqual(session, SIGNED_OUT)

    # Edge: the stored revision must equal the one editing began with (4)
    def test_B1_revision_one_below(self):
        self.check_refused(CHANGED, record=make_record(revision=3))

    def test_B2_revision_equal(self):
        record = make_record(revision=4)
        self.check_saved(make_session(revision=4), record)
        self.assertEqual(record["revision"], 5)

    def test_B3_revision_one_above(self):
        self.check_refused(CHANGED, record=make_record(revision=5))

    def test_B4_lowest_revision(self):
        record = make_record(revision=1)
        self.check_saved(make_session(revision=1), record)
        self.assertEqual(record["revision"], 2)

    def test_B5_very_large_revision(self):
        record = make_record(revision=999999)
        self.check_saved(make_session(revision=999999), record)
        self.assertEqual(record["revision"], 1000000)

    # Edge: at least one changed field
    def test_B6_zero_changed_fields(self):
        self.check_refused(BLANK, session=make_session({}))

    def test_B7_one_changed_field(self):
        self.check_saved(make_session({"headline": "New"}), make_record())

    def test_B8_two_changed_fields(self):
        self.check_saved(make_session({"headline": "New", "phone": "07"}),
                         make_record())

    # Edge: a value needs at least one character that is not a space
    def test_B9_value_length_0(self):
        self.check_refused(BLANK, session=make_session({"headline": ""}))

    def test_B10_value_one_space(self):
        self.check_refused(BLANK, session=make_session({"headline": " "}))

    def test_B11_value_length_1(self):
        record = make_record()
        self.check_saved(make_session({"headline": "N"}), record)
        self.assertEqual(record["headline"], "N")

    def test_B12_one_character_between_spaces(self):
        self.check_saved(make_session({"headline": " N "}), make_record())

    def test_B13_very_long_value(self):
        record = make_record()
        self.check_saved(make_session({"headline": "N" * 5000}), record)
        self.assertEqual(len(record["headline"]), 5000)

    def test_B14_number_zero_is_not_blank(self):
        record = make_record()
        self.check_saved(make_session({"distance": 0}), record)
        self.assertEqual(record["distance"], 0)

    # Edge: signed in means the email is not empty
    def test_B15_email_length_0(self):
        self.check_refused(NOBODY, session=make_session(email=""))

    def test_B16_email_length_1(self):
        self.check_saved(make_session(email="s"), make_record())

    def test_B17_session_without_an_email(self):
        self.check_refused(NOBODY, session={"role": "seeker"})

    def test_B18_session_without_unsaved_work(self):
        session = {"email": SAM}
        self.assertEqual(sign_out(session, "", {}), PLAIN)
        self.assertEqual(session, SIGNED_OUT)

    # Edge: action words one letter away from a real one
    def test_B19_action_one_letter_short(self):
        for action in ["sav", "discar", "cance"]:
            with self.subTest(action=action):
                self.check_refused(CHOOSE, action=action)

    def test_B20_action_exact(self):
        for action, message in [("save", SAVED), ("discard", DISCARDED),
                                ("cancel", CANCELLED)]:
            with self.subTest(action=action):
                self.assertEqual(
                    sign_out(make_session(), action, make_record()),
                    message)

    def test_B21_action_one_letter_long(self):
        for action in ["saves", "discards", "cancels"]:
            with self.subTest(action=action):
                self.check_refused(CHOOSE, action=action)

    def test_B22_action_length_0(self):
        self.check_refused(CHOOSE, action="")

    def test_B23_action_with_a_space_or_a_capital(self):
        for action in ["save ", " save", "Save", "CANCEL"]:
            with self.subTest(action=action):
                self.check_refused(CHOOSE, action=action)


if __name__ == "__main__":
    unittest.main()
