"""WHITE-BOX TEST: LOOP TESTING for US04 resolve_sign_out.
Technique: loop testing. Each loop is run with 0, 1, 2, a typical number
and many passes, and left early where it can exit early.
resolve_sign_out has no loop of its own, so the loops tested are in the
helpers it calls:
    Loop 1  for field in changes (_valid_changes, exits early at the
            first blank value)
    Loop 2  for index in range(len(records)) (save_record, never exits
            early)"""
import unittest
from unittest import mock

from jobfinder import accounts

SAM = "sam@example.com"
BLANK = "Error: your unsaved changes include a blank value"
SAVED = "Your changes were saved and you are signed out"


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


def make_changes(count, blank=None):
    """Changes f1 ... fN. Field number `blank` has a blank value."""
    changes = {}
    for number in range(1, count + 1):
        changes["f%d" % number] = "" if number == blank else "value"
    return changes


class TestValidChangesLoop(unittest.TestCase):
    """Loop 1: for field in changes (in _valid_changes)."""

    def save(self, changes):
        return sign_out(make_session(changes), "save", make_record())

    def test_zero_passes(self):
        self.assertEqual(self.save(make_changes(0)), BLANK)

    def test_one_pass(self):
        self.assertEqual(self.save(make_changes(1)), SAVED)

    def test_one_pass_blank(self):
        self.assertEqual(self.save(make_changes(1, blank=1)), BLANK)

    def test_two_passes(self):
        self.assertEqual(self.save(make_changes(2)), SAVED)

    def test_two_passes_blank_on_first_leaves_early(self):
        self.assertEqual(self.save(make_changes(2, blank=1)), BLANK)

    def test_two_passes_blank_on_last(self):
        self.assertEqual(self.save(make_changes(2, blank=2)), BLANK)

    def test_typical_passes(self):
        self.assertEqual(self.save(make_changes(5)), SAVED)

    def test_typical_passes_blank_in_the_middle(self):
        self.assertEqual(self.save(make_changes(5, blank=3)), BLANK)

    def test_many_passes(self):
        self.assertEqual(self.save(make_changes(100)), SAVED)

    def test_many_passes_blank_on_last(self):
        self.assertEqual(self.save(make_changes(100, blank=100)), BLANK)


class TestSaveRecordLoop(unittest.TestCase):
    """Loop 2: for index in range(len(records)) (in save_record)."""

    def save_into(self, stored):
        """Sign out with save, and return the list that would be written.

        The data file itself is replaced by a fake one.
        """
        with mock.patch("jobfinder.load_data",
                        return_value={"profiles": stored}), \
                mock.patch("jobfinder.save_data",
                           return_value=True) as write:
            message = accounts.resolve_sign_out(make_session(), "save",
                                                make_record())
        self.assertEqual(message, SAVED)
        return write.call_args[0][0]["profiles"]

    def others(self, count):
        return [{"id": "X%d" % (i + 1)} for i in range(count)]

    def check_replaced(self, before, after):
        """Our record is replaced where it stood, the others are kept."""
        written = self.save_into(self.others(before) + [make_record()]
                                 + self.others(after))
        self.assertEqual(len(written), before + 1 + after)
        self.assertEqual(written[before]["headline"], "New headline")
        self.assertEqual(written[:before], self.others(before))
        self.assertEqual(written[before + 1:], self.others(after))

    def test_zero_passes_record_is_added(self):
        written = self.save_into([])
        self.assertEqual([r["id"] for r in written], ["P1"])

    def test_one_pass_match(self):
        self.check_replaced(0, 0)

    def test_one_pass_no_match_record_is_added(self):
        written = self.save_into(self.others(1))
        self.assertEqual([r["id"] for r in written], ["X1", "P1"])

    def test_two_passes_match_on_first(self):
        self.check_replaced(0, 1)

    def test_two_passes_match_on_second(self):
        self.check_replaced(1, 0)

    def test_typical_passes_match_in_the_middle(self):
        self.check_replaced(2, 2)

    def test_many_passes_match_on_last(self):
        self.check_replaced(99, 0)


if __name__ == "__main__":
    unittest.main()
