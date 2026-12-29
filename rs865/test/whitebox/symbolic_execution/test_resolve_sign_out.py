"""WHITE-BOX TEST: SYMBOLIC EXECUTION for US04 resolve_sign_out.

Technique: symbolic execution (research component).
The function is run on SYMBOLS instead of real values:
    e = signed-in email, u = the unsaved work, a = action,
    r = the stored record, c = the changed fields,
    x = r's revision, y = the revision when editing began,
    s = whether the save works.
At every `if` the run splits in two, and each branch adds a condition to
the PATH CONDITION (PC). Solving a PC gives real inputs for that path. A
PC with no solution is an INFEASIBLE path.

The decisions (predicates), in order:
    P1  e == ""                          P6  r is empty
    P2  u is empty                       P7a c has no fields
    P3  a not in {save, discard, cancel} P7b a value in c is blank
    P4  a == cancel                      P8  x != y
    P5  a == discard                     P9  the save fails

SYMBOLIC TREE (T = true, F = false):

    P1 --T--> L1   not signed in
     F
    P2 --T--> L2   signed out
     F
    P3 --T--> L3   choose save, discard or cancel
     F
    P4 --T--> L4   cancelled
     F
    P5 --T--> L5   discarded
     F                                 (here a == save)
    P6 --T--> L6   record gone
     F
    P7a -T--> L7a  no changed fields
     F
    P7b -T--> L7b  blank value
     F
    P8 --T--> L8   record changed since editing began
     F
    P9 --T--> L9   save fails, record restored
     F
         L10  saved and signed out

PATH CONDITIONS AND SOLVED VALUES ("not" = that predicate is false):
    PC1  = P1                              e = ""
    PC2  = not P1 and P2                   u = {}
    PC3  = not P1, P2 and P3               a = "logout"
    PC4  = not P1 to P3 and P4             a = "cancel"
    PC5  = not P1 to P4 and P5             a = "discard"
    PC6  = not P1 to P5 and P6             a = "save", r = {}
    PC7a = not P1 to P6 and P7a            c = {}
    PC7b = not P1 to P7a and P7b           c = {headline: ""}
    PC8  = not P1 to P7b and P8            x = 5, y = 4
    PC9  = not P1 to P8 and P9             x = 4, y = 4, s = no
    PC10 = not P1 to P9                    x = 4, y = 4, s = yes

INFEASIBLE:
    P4 and P5: one action cannot equal both "cancel" and "discard".
    P7a and P7b: with no fields there is no value that could be blank.

Each test checks that the solved inputs satisfy the path condition, then
runs the function on them."""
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


def predicates(session, action, record, saves):
    """Work out P1 to P9 from the inputs alone (not from the function)."""
    pending = session["pending"]
    changes = pending.get("changes", {})
    return {
        "P1": session["email"] == "",
        "P2": pending == {},
        "P3": action not in ["save", "discard", "cancel"],
        "P4": action == "cancel",
        "P5": action == "discard",
        "P6": record == {},
        "P7a": len(changes) == 0,
        "P7b": any(str(value).strip() == "" for value in changes.values()),
        "P8": record.get("revision") != pending.get("revision"),
        "P9": not saves,
    }


# leaf: (session, action, record, save works?, expected message)
PATHS = {
    "L1": (make_session(email=""), "save", make_record(), True, NOBODY),
    "L2": ({"email": SAM, "role": "seeker", "pending": {}}, "save",
           make_record(), True, PLAIN),
    "L3": (make_session(), "logout", make_record(), True, CHOOSE),
    "L4": (make_session(), "cancel", make_record(), True, CANCELLED),
    "L5": (make_session(), "discard", make_record(), True, DISCARDED),
    "L6": (make_session(), "save", {}, True, GONE),
    "L7a": (make_session({}), "save", make_record(), True, BLANK),
    "L7b": (make_session({"headline": ""}), "save", make_record(), True,
            BLANK),
    "L8": (make_session(), "save", make_record(5), True, CHANGED),
    "L9": (make_session(), "save", make_record(), False, NOT_SAVED),
    "L10": (make_session(), "save", make_record(), True, SAVED),
}


class TestSignOutSymbolicExecution(unittest.TestCase):

    def run_path(self, leaf):
        session, action, record, saves, expected = \
            copy.deepcopy(PATHS[leaf])
        # path condition: every earlier predicate False, the leaf's True
        for name, value in predicates(session, action, record,
                                      saves).items():
            if name == leaf.replace("L", "P"):
                self.assertTrue(value, (leaf, name))
                break
            self.assertFalse(value, (leaf, name))
        self.assertEqual(sign_out(session, action, record, saves), expected)

    def test_path_L1_PC1(self):
        self.run_path("L1")

    def test_path_L2_PC2(self):
        self.run_path("L2")

    def test_path_L3_PC3(self):
        self.run_path("L3")

    def test_path_L4_PC4(self):
        self.run_path("L4")

    def test_path_L5_PC5(self):
        self.run_path("L5")

    def test_path_L6_PC6(self):
        self.run_path("L6")

    def test_path_L7a_PC7a(self):
        self.run_path("L7a")

    def test_path_L7b_PC7b(self):
        self.run_path("L7b")

    def test_path_L8_PC8(self):
        self.run_path("L8")

    def test_path_L9_PC9(self):
        self.run_path("L9")

    def test_path_L10_PC10(self):
        self.run_path("L10")

    def test_infeasible_P4_and_P5(self):
        for action in ["save", "discard", "cancel", "logout", ""]:
            values = predicates(make_session(), action, make_record(), True)
            self.assertFalse(values["P4"] and values["P5"], action)

    def test_infeasible_P7a_and_P7b(self):
        for changes in [{}, {"headline": ""}, {"headline": "New"}]:
            values = predicates(make_session(changes), "save",
                                make_record(), True)
            self.assertFalse(values["P7a"] and values["P7b"], changes)


if __name__ == "__main__":
    unittest.main()
