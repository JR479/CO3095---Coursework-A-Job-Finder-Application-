"""WHITE-BOX TEST: MUTATION TESTING for US04 resolve_sign_out.
Technique: mutation testing. Small faults (mutants) are put into a copy
of the code using mutation operators. A mutant is killed if the test
cases give a different result for it.
Mutation score = killed mutants / total mutants (equivalent mutants,
which cannot change the result, are listed apart and not counted).
ROR changes a comparison, UOI adds or removes `not`, SVR changes a
value, SDL deletes a statement.
To print the score:
python -m rs865.test.whitebox.mutation_testing.test_resolve_sign_out"""
import copy
import types
import unittest
from pathlib import Path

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


NEW = dict(make_record(), headline="New headline", revision=5)

# (session, action, record, save works?, message, session after,
#  record after). None = the same as before the call.
CASES = [
    (dict(SIGNED_OUT), "save", make_record(), True, NOBODY, None, None),
    (make_session(email=""), "save", make_record(), True, NOBODY, None,
     None),
    ({"role": "seeker"}, "save", make_record(), True, NOBODY, None, None),
    ({"email": SAM, "role": "seeker", "pending": {}}, "", {}, True, PLAIN,
     SIGNED_OUT, None),
    (make_session(), "logout", make_record(), True, CHOOSE, None, None),
    (make_session(), "cancel", make_record(), True, CANCELLED, None, None),
    (make_session(), "discard", make_record(), True, DISCARDED, SIGNED_OUT,
     None),
    (make_session(), "save", {}, True, GONE, None, None),
    (make_session({}), "save", make_record(), True, BLANK, None, None),
    (make_session({"headline": ""}), "save", make_record(), True, BLANK,
     None, None),
    (make_session({"headline": "  "}), "save", make_record(), True, BLANK,
     None, None),
    (make_session({"headline": "New", "phone": ""}), "save", make_record(),
     True, BLANK, None, None),
    (make_session(), "save", make_record(3), True, CHANGED, None, None),
    (make_session(), "save", make_record(5), True, CHANGED, None, None),
    (make_session(), "save", make_record(), False, NOT_SAVED, None, None),
    (make_session(), "save", make_record(), True, SAVED, SIGNED_OUT, NEW),
]

# (operator, old text in the code, new text)
MUTANTS = [
    # decision 1
    ("ROR", 'if session.get("email", "") == "":\n        return "You',
     'if session.get("email", "") != "":\n        return "You'),
    ("SVR", 'if session.get("email", "") == "":\n        return "You',
     'if session.get("email", "x") == "":\n        return "You'),
    # decision 2
    ("UOI", 'if not pending:', 'if pending:'),
    ("SDL", '_end_session(session)\n        return "Signed out"',
     'return "Signed out"'),
    # decision 3
    ("UOI", 'if action not in ["save", "discard", "cancel"]:',
     'if action in ["save", "discard", "cancel"]:'),
    ("SVR", '["save", "discard", "cancel"]', '["discard", "cancel"]'),
    ("SVR", '["save", "discard", "cancel"]', '["save", "cancel"]'),
    ("SVR", '["save", "discard", "cancel"]', '["save", "discard"]'),
    # decision 4
    ("ROR", 'action == "cancel"', 'action != "cancel"'),
    # decision 5
    ("ROR", 'action == "discard"', 'action != "discard"'),
    ("SDL", '_end_session(session)\n        return "Signed out. Your',
     'return "Signed out. Your'),
    # decision 6
    ("UOI", 'if not saved_record:', 'if saved_record:'),
    # decision 7
    ("UOI", 'if not _valid_changes(', 'if _valid_changes('),
    # decision 8
    ("ROR", 'saved_record["revision"] != pending["revision"]',
     'saved_record["revision"] == pending["revision"]'),
    ("ROR", 'saved_record["revision"] != pending["revision"]',
     'saved_record["revision"] > pending["revision"]'),
    ("ROR", 'saved_record["revision"] != pending["revision"]',
     'saved_record["revision"] < pending["revision"]'),
    # saving
    ("SDL", 'backup = dict(saved_record)', 'backup = saved_record'),
    ("SDL", 'saved_record.update(pending["changes"])', 'pass'),
    ("SVR", 'saved_record["revision"] + 1', 'saved_record["revision"] + 2'),
    ("SVR", 'saved_record["revision"] + 1', 'saved_record["revision"] - 1'),
    ("SDL", 'saved_record["revision"] = saved_record["revision"] + 1',
     'pass'),
    # decision 9
    ("UOI", 'if not save_record(pending["collection"]',
     'if save_record(pending["collection"]'),
    ("SVR", 'save_record(pending["collection"], saved_record)',
     'save_record("accounts", saved_record)'),
    ("SDL", '_restore(saved_record, backup)', 'pass'),
    ("SDL", '_end_session(session)\n    return "Your changes',
     'return "Your changes'),
    # helper _end_session
    ("SDL", 'session["email"] = ""\n    session["role"] = ""',
     'session["role"] = ""'),
    ("SDL", 'session["email"] = ""\n    session["role"] = ""',
     'session["email"] = ""'),
    ("SDL", 'session["role"] = ""\n    session["pending"] = {}',
     'session["role"] = ""'),
    # helper _valid_changes
    ("ROR", 'if len(changes) == 0:', 'if len(changes) != 0:'),
    ("SVR", 'if len(changes) == 0:', 'if len(changes) == 1:'),
    ("ROR", 'if str(changes[field]).strip() == "":',
     'if str(changes[field]).strip() != "":'),
    ("SDL", 'str(changes[field]).strip() == ""',
     'str(changes[field]) == ""'),
]

# Changes that cannot alter the result of any input (equivalent mutants).
EQUIVALENT = [
    # a length is never below 0
    ("ROR", 'if len(changes) == 0:', 'if len(changes) <= 0:'),
    # the same copy made in another way
    ("SVR", 'backup = dict(saved_record)', 'backup = saved_record.copy()'),
]


def load_module(old=None, new=None):
    """Copy of accounts.py with one mutation applied (none if old is None)."""
    source = Path(accounts.__file__).read_text(encoding="utf-8")
    if old is not None:
        if source.count(old) != 1:
            raise AssertionError("mutation target must appear once: " + old)
        source = source.replace(old, new)
    module = types.ModuleType("mutant_accounts")
    exec(compile(source, "<mutant>", "exec"), module.__dict__)
    return module


def suite_passes(module):
    """True if the module gives the expected result for every case."""
    for (session, action, record, saves, message, session_after,
         record_after) in CASES:
        if session_after is None:
            session_after = session
        if record_after is None:
            record_after = record
        session, record = copy.deepcopy((session, record))
        module.save_record = (lambda collection, item, works=saves:
                              works and collection == "profiles")
        try:
            result = module.resolve_sign_out(session, action, record)
        except Exception:        # a mutant that crashes is also killed
            return False
        if (result, session, record) != (message, session_after,
                                         record_after):
            return False
    return True


def run_mutants(mutants=MUTANTS):
    """Return a list of (operator, new text, killed?) for every mutant."""
    results = []
    for operator, old, new in mutants:
        killed = not suite_passes(load_module(old, new))
        results.append((operator, new, killed))
    return results


class TestSignOutMutation(unittest.TestCase):

    def test_original_code_passes_every_case(self):
        self.assertTrue(suite_passes(load_module()))

    def test_every_mutant_is_killed(self):
        for operator, new, killed in run_mutants():
            with self.subTest(operator=operator, mutant=new):
                self.assertTrue(killed, "mutant survived: " + new)

    def test_equivalent_mutants_cannot_be_killed(self):
        for operator, new, killed in run_mutants(EQUIVALENT):
            with self.subTest(operator=operator, mutant=new):
                self.assertFalse(killed, "this mutant changes behaviour")

    def test_mutation_score_is_at_least_85_percent(self):
        results = run_mutants()
        score = sum(1 for r in results if r[2]) / len(results)
        self.assertGreaterEqual(score, 0.85)


if __name__ == "__main__":
    done = run_mutants()
    for operator, new, killed in done:
        print("KILLED  " if killed else "SURVIVED", operator, repr(new))
    print("Mutation score:", sum(1 for r in done if r[2]), "/", len(done))
    for operator, new, killed in run_mutants(EQUIVALENT):
        print("EQUIVALENT (not counted)", operator, repr(new))
    unittest.main()
