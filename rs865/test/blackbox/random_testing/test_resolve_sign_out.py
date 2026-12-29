"""BLACK-BOX TEST: RANDOM TESTING for US04 resolve_sign_out.
Technique: random testing with the input space constrained.
Random sessions, actions, changes and records are made from small pools
of useful values, with a fixed seed so every run is the same. The
oracle is a set of properties that must hold for every random input."""
import copy
import random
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


SEED = 2026
RUNS = 3000
ENDED = [PLAIN, DISCARDED, SAVED]         # messages that sign the user out
ACTIONS = ["save", "save", "save", "discard", "cancel", "", "Save", "quit"]
FIELDS = ["headline", "phone", "name", "postcode"]
VALUES = ["New", "x", "LE1 7RH", " a ", 0, 25, "", "   "]


def random_case(rng):
    """Return (session, action, record, does the save work?)."""
    changes = {}
    for field in rng.sample(FIELDS, rng.choice([0, 1, 1, 2, 4])):
        changes[field] = rng.choice(VALUES)
    revision = rng.randint(1, 50)
    session = make_session(changes, revision,
                           rng.choice([SAM, SAM, SAM, "p@x.com", ""]))
    if rng.random() < 0.1:
        session["pending"] = {}
    record = make_record(revision + rng.choice([0, 0, 0, 0, -1, 1]))
    if rng.random() < 0.1:
        record = {}
    return session, rng.choice(ACTIONS), record, rng.random() < 0.85


def random_valid_save(rng):
    """Return a session and record that meet every rule for saving."""
    changes = {}
    for field in rng.sample(FIELDS, rng.randint(1, 4)):
        changes[field] = rng.choice(VALUES[:6])
    revision = rng.randint(1, 50)
    return make_session(changes, revision), make_record(revision)


class TestSignOutRandom(unittest.TestCase):

    def test_properties_hold_for_random_inputs(self):
        rng = random.Random(SEED)
        seen = set()
        for _ in range(RUNS):
            session, action, record, saves = random_case(rng)
            before = copy.deepcopy((session, record))
            message = sign_out(session, action, record, saves)
            info = (before, action, saves, message)
            seen.add(message)
            if message in ENDED:
                # signed out: the session is completely cleared
                self.assertEqual(session, SIGNED_OUT, info)
            else:
                # anything else leaves the session as it was
                self.assertEqual(session, before[0], info)
            if message == SAVED:
                self.assertEqual(action, "save", info)
                expected = dict(before[1])
                expected.update(before[0]["pending"]["changes"])
                expected["revision"] = before[1]["revision"] + 1
                self.assertEqual(record, expected, info)
            else:
                # the record only ever changes when it is saved
                self.assertEqual(record, before[1], info)
        # the random inputs reached all ten possible messages
        self.assertEqual(seen, {NOBODY, PLAIN, CHOOSE, CANCELLED, DISCARDED,
                                GONE, BLANK, CHANGED, NOT_SAVED, SAVED})

    def test_a_valid_save_always_succeeds(self):
        rng = random.Random(SEED + 1)
        for _ in range(500):
            session, record = random_valid_save(rng)
            self.assertEqual(sign_out(session, "save", record), SAVED)

    def test_a_failed_save_can_be_tried_again(self):
        rng = random.Random(SEED + 2)
        for _ in range(500):
            session, record = random_valid_save(rng)
            self.assertEqual(sign_out(session, "save", record, False),
                             NOT_SAVED)
            self.assertEqual(sign_out(session, "save", record), SAVED)

    def test_cancel_any_number_of_times_loses_nothing(self):
        rng = random.Random(SEED + 3)
        for _ in range(300):
            session, record = random_valid_save(rng)
            before = copy.deepcopy((session, record))
            for _ in range(rng.randint(1, 5)):
                self.assertEqual(sign_out(session, "cancel", record),
                                 CANCELLED)
            self.assertEqual((session, record), before)

    def test_signing_out_twice_says_not_signed_in(self):
        rng = random.Random(SEED + 4)
        for _ in range(300):
            session, record = random_valid_save(rng)
            sign_out(session, rng.choice(["save", "discard"]), record)
            self.assertEqual(sign_out(session, "save", record), NOBODY)


if __name__ == "__main__":
    unittest.main()
