"""WHITE-BOX TEST: CONCOLIC TESTING for US04 resolve_sign_out.

Technique: concolic testing (CONCrete + symbOLIC; research component).
The function is run on REAL values while the path condition is recorded.
To find a new path, one condition of an earlier run is negated, the new
conditions are solved for fresh values, and the function is run again.
Values that are not part of the change stay as they were.

The decisions, in the order the code reaches them:
    P1  nobody is signed in         P6  the record is empty
    P2  there is no unsaved work    P7a no changed fields
    P3  the action is not a choice  P7b a changed value is blank
    P4  the action is cancel        P8  the revisions differ
    P5  the action is discard       P9  the save fails

Run 1 is the seed: a good save, so all ten decisions are False:
    not P1, not P2, not P3, not P4, not P5, not P6, not P7a, not P7b,
    not P8, not P9
Each later run negates ONE of them and solves it:

    run  negated  solved change
    ---  -------  -----------------------------------
     1   none     good save (seed)
     2   P9       the save fails
     3   P8       record revision = 5 (editing began at 4)
     4   P7b      headline = ""
     5   P7a      changes = {}
     6   P6       record = {}
     7   P5       action = "discard"
     8   P4       action = "cancel"
     9   P3       action = "logout"
    10   P2       unsaved work = {}
    11   P1       email = ""

Runs 2 to 11 return at the decision that was negated, so they add no new
decisions to negate and the search stops: 11 runs, 11 different paths.
Every negation has a solution.

Each test checks the message, and that the path changed as planned: the
decisions before the negated one stay the same and the negated one
flips."""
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


def trace(session, action, record, saves):
    """The decisions a run goes through, as [(name, value), ...].

    Worked out from the inputs alone. The run stops at the first
    decision that is True.
    """
    pending = session["pending"]
    changes = pending.get("changes", {})
    decisions = [
        ("P1", session["email"] == ""),
        ("P2", pending == {}),
        ("P3", action not in ["save", "discard", "cancel"]),
        ("P4", action == "cancel"),
        ("P5", action == "discard"),
        ("P6", record == {}),
        ("P7a", len(changes) == 0),
        ("P7b", any(str(v).strip() == "" for v in changes.values())),
        ("P8", record.get("revision") != pending.get("revision")),
        ("P9", not saves),
    ]
    path = []
    for name, value in decisions:
        path.append((name, value))
        if value:
            break
    return path


# run: (negated decision, session, action, record, save works?, message)
RUNS = {
    1: (None, make_session(), "save", make_record(), True, SAVED),
    2: ("P9", make_session(), "save", make_record(), False, NOT_SAVED),
    3: ("P8", make_session(), "save", make_record(5), True, CHANGED),
    4: ("P7b", make_session({"headline": ""}), "save", make_record(), True,
        BLANK),
    5: ("P7a", make_session({}), "save", make_record(), True, BLANK),
    6: ("P6", make_session(), "save", {}, True, GONE),
    7: ("P5", make_session(), "discard", make_record(), True, DISCARDED),
    8: ("P4", make_session(), "cancel", make_record(), True, CANCELLED),
    9: ("P3", make_session(), "logout", make_record(), True, CHOOSE),
    10: ("P2", {"email": SAM, "role": "seeker", "pending": {}}, "save",
         make_record(), True, PLAIN),
    11: ("P1", make_session(email=""), "save", make_record(), True, NOBODY),
}


class TestSignOutConcolic(unittest.TestCase):

    def check_run(self, number):
        negated, session, action, record, saves, expected = \
            copy.deepcopy(RUNS[number])
        path = trace(session, action, record, saves)
        seed = trace(*RUNS[1][1:5])
        if negated is None:
            self.assertEqual(len(path), 10)
            self.assertTrue(all(not value for _, value in path))
        else:
            position = [name for name, _ in seed].index(negated)
            self.assertEqual(path[:-1], seed[:position])
            self.assertEqual(path[-1], (negated, True))
        self.assertEqual(sign_out(session, action, record, saves), expected)

    def test_run_01_seed_good_save(self):
        self.check_run(1)

    def test_run_02_negate_P9(self):
        self.check_run(2)

    def test_run_03_negate_P8(self):
        self.check_run(3)

    def test_run_04_negate_P7b(self):
        self.check_run(4)

    def test_run_05_negate_P7a(self):
        self.check_run(5)

    def test_run_06_negate_P6(self):
        self.check_run(6)

    def test_run_07_negate_P5(self):
        self.check_run(7)

    def test_run_08_negate_P4(self):
        self.check_run(8)

    def test_run_09_negate_P3(self):
        self.check_run(9)

    def test_run_10_negate_P2(self):
        self.check_run(10)

    def test_run_11_negate_P1(self):
        self.check_run(11)

    def test_eleven_runs_reach_eleven_paths(self):
        paths = {tuple(trace(*run[1:5])) for run in RUNS.values()}
        self.assertEqual(len(paths), 11)


if __name__ == "__main__":
    unittest.main()
