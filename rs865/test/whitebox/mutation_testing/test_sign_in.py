"""WHITE-BOX TEST: MUTATION TESTING for US02 sign_in.
Technique: mutation testing. Small faults (mutants) are put
into a copy of the code using mutation operators (ROR, COR, UOI, SVR, SDL).
A mutant is killed if the test cases give a different result for it.
Mutation score = killed mutants / total mutants (equivalent mutants,
which cannot change the result, are listed apart and not counted)."""
import types
import unittest
from pathlib import Path

from jobfinder import accounts

NOW = "2026-12-14 09:00"
LOCK_END = "2026-12-14 09:15"
NO_ACCOUNT = "Error: there is no account with that email"
DISABLED = "Error: this account has been disabled"
LOCKED = "Error: too many wrong passwords, try again after "
WRONG = "Error: wrong password"
LOCKING = "Error: wrong password. The account is locked for 15 minutes"
UNVERIFIED = "Error: this email address has not been verified yet"
OTHER = ("Error: priya@example.com is signed in on this computer and "
         "must sign out first")
OK = "Signed in as Sam"
SAM = "sam@example.com"

# (email, password, account changes, session, now, expected message,
#  expected (failed_attempts, locked_until, session email, session role))
CASES = [
    ("nobody@example.com", "Leicester1", {}, {"email": ""}, NOW,
     NO_ACCOUNT, (0, "", "", None)),
    (SAM, "Leicester1", {"disabled": True}, {"email": ""}, NOW,
     DISABLED, (0, "", "", None)),
    (SAM, "Leicester1",
     {"disabled": True, "failed_attempts": 3, "locked_until": LOCK_END},
     {"email": ""}, NOW, DISABLED, (3, LOCK_END, "", None)),
    (SAM, "Leicester1", {"failed_attempts": 3, "locked_until": LOCK_END},
     {"email": ""}, NOW, LOCKED + LOCK_END, (3, LOCK_END, "", None)),
    (SAM, "wrong", {"failed_attempts": 3, "locked_until": LOCK_END},
     {"email": ""}, NOW, LOCKED + LOCK_END, (3, LOCK_END, "", None)),
    (SAM, "Leicester1", {"failed_attempts": 3, "locked_until": "2026-12-14 09:01"},
     {"email": ""}, NOW, LOCKED + "2026-12-14 09:01",
     (3, "2026-12-14 09:01", "", None)),
    (SAM, "Leicester1", {"failed_attempts": 3, "locked_until": NOW},
     {"email": ""}, NOW, OK, (0, "", SAM, "seeker")),
    (SAM, "Leicester1",
     {"failed_attempts": 3, "locked_until": "2026-12-14 08:00"},
     {"email": ""}, NOW, OK, (0, "", SAM, "seeker")),
    (SAM, "wrong", {"failed_attempts": 3, "locked_until": "2026-12-14 08:00"},
     {"email": ""}, NOW, WRONG, (1, "", "", None)),
    (SAM, "wrong", {}, {"email": ""}, NOW, WRONG, (1, "", "", None)),
    (SAM, "wrong", {"failed_attempts": 1}, {"email": ""}, NOW, WRONG,
     (2, "", "", None)),
    (SAM, "wrong", {"failed_attempts": 2}, {"email": ""}, NOW, LOCKING,
     (3, LOCK_END, "", None)),
    (SAM, "wrong", {"failed_attempts": 3}, {"email": ""}, NOW, LOCKING,
     (4, LOCK_END, "", None)),
    (SAM, "Leicester1", {"verified": False}, {"email": ""}, NOW,
     UNVERIFIED, (0, "", "", None)),
    (SAM, "wrong", {"verified": False}, {"email": ""}, NOW, WRONG,
     (1, "", "", None)),
    (SAM, "Leicester1", {"failed_attempts": 2}, {"email": ""}, NOW,
     OK, (0, "", SAM, "seeker")),
    (SAM, "Leicester1", {"failed_attempts": 1}, {"email": ""}, NOW,
     OK, (0, "", SAM, "seeker")),
    (SAM, "Leicester1", {}, {"email": ""}, NOW, OK, (0, "", SAM, "seeker")),
    (SAM, "Leicester1", {}, {"email": "priya@example.com"}, NOW, OTHER,
     (0, "", "priya@example.com", None)),
    (SAM, "wrong", {}, {"email": "priya@example.com"}, NOW, WRONG,
     (1, "", "priya@example.com", None)),
    (SAM, "Leicester1", {}, {"email": SAM}, NOW, OK, (0, "", SAM, "seeker")),
    (SAM, "Leicester1", {}, {}, NOW, OK, (0, "", SAM, "seeker")),
    (" SAM@Example.com ", "Leicester1", {}, {"email": ""}, NOW, OK,
     (0, "", SAM, "seeker")),
]

# (operator, old text in the code, new text)
MUTANTS = [
    ("ROR", '# 1.\n    if account is None:\n        return "Error: there is no',
     '# 1.\n    if account is not None:\n        return "Error: there is no'),
    ("UOI", 'if account["disabled"]:', 'if not account["disabled"]:'),
    ("ROR", 'now < account["locked_until"]', 'now <= account["locked_until"]'),
    ("ROR", 'now < account["locked_until"]', 'now > account["locked_until"]'),
    ("COR", '!= "" and now < account["locked_until"]',
     '!= "" or now < account["locked_until"]'),
    ("ROR", '!= "" and now < account["locked_until"]',
     '== "" and now < account["locked_until"]'),
    ("SDL", 'account["locked_until"] = ""\n        account["failed_attempts"] = 0',
     'account["failed_attempts"] = 0'),
    ("SDL", 'account["locked_until"] = ""\n        account["failed_attempts"] = 0',
     'account["locked_until"] = ""'),
    ("ROR", 'password != account["password"]',
     'password == account["password"]'),
    ("SVR", 'account["failed_attempts"] + 1', 'account["failed_attempts"] + 2'),
    ("SVR", 'account["failed_attempts"] + 1', 'account["failed_attempts"] - 1'),
    ("ROR", 'account["failed_attempts"] >= MAX_FAILED_ATTEMPTS',
     'account["failed_attempts"] > MAX_FAILED_ATTEMPTS'),
    ("ROR", 'account["failed_attempts"] >= MAX_FAILED_ATTEMPTS',
     'account["failed_attempts"] == MAX_FAILED_ATTEMPTS'),
    ("SVR", 'MAX_FAILED_ATTEMPTS = 3', 'MAX_FAILED_ATTEMPTS = 2'),
    ("SVR", 'MAX_FAILED_ATTEMPTS = 3', 'MAX_FAILED_ATTEMPTS = 4'),
    ("SVR", 'LOCKOUT_MINUTES = 15', 'LOCKOUT_MINUTES = 16'),
    ("SDL", 'account["locked_until"] = add_minutes(now, LOCKOUT_MINUTES)',
     'pass'),
    ("UOI", 'if not account["verified"]:', 'if account["verified"]:'),
    ("ROR", 'if account["failed_attempts"] > 0:\n        account',
     'if account["failed_attempts"] < 0:\n        account'),
    ("SDL", 'if account["failed_attempts"] > 0:\n        account["failed_attempts"] = 0',
     'if account["failed_attempts"] > 0:\n        pass'),
    ("COR", 'not in ["", account["email"]]', 'in ["", account["email"]]'),
    ("SVR", 'not in ["", account["email"]]', 'not in [account["email"]]'),
    ("SVR", 'session.get("email", "")', 'session.get("email", "x")'),
    ("SDL", 'session["email"] = account["email"]', 'pass'),
    ("SDL", 'session["role"] = account["role"]', 'pass'),
    ("SDL", 'session["pending"] = session.get("pending", {})', 'pass'),
    ("SVR", 'return "Signed in as " + account["name"]',
     'return "Signed in"'),
]

# Changes that cannot alter the result of any input (equivalent mutants).
EQUIVALENT = [
    ("COR", 'account["locked_until"] != "" and now < account["locked_until"]',
     'True and now < account["locked_until"]'),
    ("ROR", 'if account["failed_attempts"] > 0:\n        account',
     'if account["failed_attempts"] >= 0:\n        account'),
]


def load_module(old=None, new=None):
    """Copy of accounts.py with one mutation applied (none if old is None)."""
    source = Path(accounts.__file__).read_text(encoding="utf-8")
    if old is not None:
        if source.count(old) < 1:
            raise AssertionError("mutation target not found: " + old)
        source = source.replace(old, new, 1)
    module = types.ModuleType("mutant_accounts")
    exec(compile(source, "<mutant>", "exec"), module.__dict__)
    return module


def suite_passes(module):
    """True if the module gives the expected result for every case."""
    for email, password, changes, session, now, expected, state in CASES:
        account = {"id": "U1", "name": "Sam", "email": SAM,
                   "password": "Leicester1", "role": "seeker",
                   "verified": True, "disabled": False,
                   "failed_attempts": 0, "locked_until": ""}
        account.update(changes)
        session = dict(session)
        try:
            message = module.sign_in(email, password, [account], session, now)
        except Exception:        # a mutant that crashes is also killed
            return False
        if message != expected:
            return False
        if (account["failed_attempts"], account["locked_until"],
                session.get("email", ""), session.get("role")) != state:
            return False
        if message == OK and session.get("pending") != {}:
            return False
    return True


def run_mutants(mutants=MUTANTS):
    """Return a list of (operator, new text, killed?) for every mutant."""
    results = []
    for operator, old, new in mutants:
        killed = not suite_passes(load_module(old, new))
        results.append((operator, new, killed))
    return results


class TestSignInMutation(unittest.TestCase):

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
    for operator, new, killed in run_mutants():
        print(("KILLED  " if killed else "SURVIVED"), operator, new)
    done = run_mutants()
    print("Mutation score:", sum(1 for r in done if r[2]), "/", len(done))
    for operator, new, killed in run_mutants(EQUIVALENT):
        print("EQUIVALENT (not counted)", operator, new)
    unittest.main()