"""WHITE-BOX TEST: MUTATION TESTING for US03 complete_password_reset.
Technique: mutation testing. Small faults (mutants) are put
into a copy of the code using mutation operators (ROR, COR, UOI, SVR,
SDL, SIN). A mutant is killed if the test cases give a different result
for it. Mutation score = killed mutants / total mutants (equivalent
mutants, which cannot change the result, are listed apart and not
counted).
ROR changes a comparison, COR changes and/or, UOI adds or removes `not`,
SVR changes a value, SDL deletes a statement, SIN inserts a statement."""
import types
import unittest
from pathlib import Path

from jobfinder import accounts

NOW = "2026-12-14 09:00"
SAM = "sam@example.com"
PRIYA = "priya@example.com"
LOCK_END = "2026-12-14 09:15"
EXPIRES = "2026-12-14 09:30"
FORMAT = "Error: a reset code is 6 digits"
UNKNOWN = "Error: that reset code is not recognised"
DIFFERENT = "Error: that reset code was sent to a different account"
USED = "Error: that reset code has already been used"
EXPIRED = "Error: that reset code has expired, ask for a new one"
WEAK = ("Error: the password needs 8 characters with a capital, a small "
        "letter and a number")
SAME = "Error: the new password is the same as the old one"
MISMATCH = "Error: the two passwords do not match"
NOT_SAVED = "Error: the new password could not be saved"
OK = "Password changed. You can now sign in"
GOOD = ("123456", SAM, EXPIRES, False)     # (code, email, expires, used)

# (email, code, new, confirm, records, now, save works?, expected message,
#  index of the record that must end up used, or None for an error)
CASES = [
    (SAM, "123456", "Maple2026", "Maple2026", [GOOD], NOW, True, OK, 0),
    (SAM, "12345", "Maple2026", "Maple2026", [GOOD], NOW, True, FORMAT,
     None),
    (SAM, "1234567", "Maple2026", "Maple2026", [GOOD], NOW, True, FORMAT,
     None),
    (SAM, "12345a", "Maple2026", "Maple2026", [GOOD], NOW, True, FORMAT,
     None),
    (SAM, "abcdef", "Maple2026", "Maple2026", [GOOD], NOW, True, FORMAT,
     None),
    (SAM, "999999", "Maple2026", "Maple2026", [GOOD], NOW, True, UNKNOWN,
     None),
    (SAM, "123456", "Maple2026", "Maple2026", [], NOW, True, UNKNOWN,
     None),
    ("nobody@example.com", "123456", "Maple2026", "Maple2026", [GOOD],
     NOW, True, DIFFERENT, None),
    (SAM, "123456", "Maple2026", "Maple2026",
     [("123456", PRIYA, EXPIRES, False)], NOW, True, DIFFERENT, None),
    (SAM, "123456", "Maple2026", "Maple2026",
     [("123456", SAM, EXPIRES, True)], NOW, True, USED, None),
    (SAM, "123456", "Maple2026", "Maple2026", [GOOD],
     "2026-12-14 09:31", True, EXPIRED, None),
    (SAM, "123456", "Maple2026", "Maple2026", [GOOD],
     "2026-12-14 09:30", True, OK, 0),
    (SAM, "123456", "Maple2026", "Maple2026", [GOOD],
     "2026-12-14 09:29", True, OK, 0),
    (SAM, "123456", "maple2026", "maple2026", [GOOD], NOW, True, WEAK,
     None),
    (SAM, "123456", "Leicester1", "Leicester1", [GOOD], NOW, True, SAME,
     None),
    (SAM, "123456", "Maple2026", "Maple2027", [GOOD], NOW, True, MISMATCH,
     None),
    (SAM, "123456", "Maple2026", "Maple2026", [GOOD], NOW, False,
     NOT_SAVED, None),
    # two records with the same code: the newest one counts
    (SAM, "123456", "Maple2026", "Maple2026",
     [("123456", SAM, EXPIRES, False), ("123456", SAM, EXPIRES, False)],
     NOW, True, OK, 1),
    (SAM, "123456", "Maple2026", "Maple2026",
     [("123456", SAM, EXPIRES, False), ("123456", SAM, EXPIRES, True)],
     NOW, True, USED, None),
    # the matching record is not the first one
    (SAM, "123456", "Maple2026", "Maple2026",
     [("654321", SAM, EXPIRES, False), GOOD], NOW, True, OK, 1),
    (" SAM@Example.com ", "123456", "Maple2026", "Maple2026", [GOOD], NOW,
     True, OK, 0),
]

# (operator, old text in the code, new text)
MUTANTS = [
    ("ROR", 'len(code) != 6 or', 'len(code) == 6 or'),
    ("ROR", 'len(code) != 6 or', 'len(code) < 6 or'),
    ("ROR", 'len(code) != 6 or', 'len(code) > 6 or'),
    ("COR", 'len(code) != 6 or not code.isdigit()',
     'len(code) != 6 and not code.isdigit()'),
    ("UOI", 'or not code.isdigit()', 'or code.isdigit()'),
    ("ROR", 'if record is None:', 'if record is not None:'),
    ("COR", 'account is None or record["email"]',
     'account is None and record["email"]'),
    ("ROR", 'record["email"] != account["email"]',
     'record["email"] == account["email"]'),
    ("UOI", 'if record["used"]:', 'if not record["used"]:'),
    ("ROR", 'now > record["expires"]', 'now >= record["expires"]'),
    ("ROR", 'now > record["expires"]', 'now < record["expires"]'),
    ("UOI", 'if not is_strong_password(new_password):',
     'if is_strong_password(new_password):'),
    ("ROR", 'new_password == account["password"]',
     'new_password != account["password"]'),
    ("ROR", 'new_password != confirm_password',
     'new_password == confirm_password'),
    ("SDL", 'account["password"] = new_password\n    account["failed_attempts"] = 0',
     'account["failed_attempts"] = 0'),
    ("SDL", 'account["failed_attempts"] = 0\n    account["locked_until"] = ""\n    # 9.',
     'account["locked_until"] = ""\n    # 9.'),
    ("SDL", 'account["failed_attempts"] = 0\n    account["locked_until"] = ""\n    # 9.',
     'account["failed_attempts"] = 0\n    # 9.'),
    ("SVR", 'account["failed_attempts"] = 0\n    account["locked_until"] = ""\n    # 9.',
     'account["failed_attempts"] = 1\n    account["locked_until"] = ""\n    # 9.'),
    ("UOI", 'if not save_record("accounts", account):\n        _restore',
     'if save_record("accounts", account):\n        _restore'),
    ("SDL", '_restore(account, backup)', 'pass'),
    ("SDL", 'backup = dict(account)', 'backup = account'),
    ("SDL", 'record["used"] = True\n    return "Password changed',
     'pass\n    return "Password changed'),
    ("SVR", 'record["used"] = True\n    return "Password changed',
     'record["used"] = False\n    return "Password changed'),
    ("SVR", 'return "Password changed. You can now sign in"',
     'return "Password changed"'),
    # helper _find_code
    ("ROR", 'if record["code"] == code:', 'if record["code"] != code:'),
    ("SDL", 'found = record\n    return found', 'pass\n    return found'),
    ("SIN", 'found = record\n    return found',
     'found = record\n            break\n    return found'),
    # helper issue_reset_code
    ("ROR", 'if account is None:\n        return ""',
     'if account is not None:\n        return ""'),
    ("SVR", 'random.randint(100000, 999999)', 'random.randint(10000, 999999)'),
    ("SVR", 'random.randint(100000, 999999)',
     'random.randint(100000, 9999999)'),
    ("SVR", 'CODE_MINUTES = 30', 'CODE_MINUTES = 31'),
    ("SVR", '"used": False})\n    return code', '"used": True})\n    return code'),
]

# Changes that cannot alter the result of any input (equivalent mutants).
EQUIVALENT = [
    ("COR", 'len(code) != 6 or not code.isdigit()',
     'not code.isdigit() or len(code) != 6'),
    ("SVR", 'backup = dict(account)', 'backup = account.copy()'),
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


def reset_cases_pass(module):
    for (email, code, new, confirm, specs, now, saves, expected,
         used_index) in CASES:
        account = {"id": "U1", "name": "Sam", "email": SAM,
                   "password": "Leicester1", "failed_attempts": 2,
                   "locked_until": LOCK_END}
        records = [{"id": "C%d" % (i + 1), "code": c, "email": e,
                    "expires": x, "used": u}
                   for i, (c, e, x, u) in enumerate(specs)]
        before = [r["used"] for r in records]
        module.save_record = lambda name, record, saves=saves: saves
        try:
            message = module.complete_password_reset(
                email, code, new, confirm, [account], records, now)
        except Exception:        # a mutant that crashes is also killed
            return False
        if message != expected:
            return False
        flags = [r["used"] for r in records]
        if used_index is None:
            if (flags != before or account.get("password") != "Leicester1"
                    or account.get("failed_attempts") != 2
                    or account.get("locked_until") != LOCK_END):
                return False
        else:
            want = list(before)
            want[used_index] = True
            if (flags != want or account.get("password") != new
                    or account.get("failed_attempts") != 0
                    or account["locked_until"] != ""):
                return False
    return True


def issue_cases_pass(module):
    for pick, expected in ((lambda a, b: a, "100000"),
                           (lambda a, b: b, "999999")):
        module.random = types.SimpleNamespace(randint=pick)
        account = {"id": "U1", "name": "Sam", "email": SAM}
        box = []
        try:
            if module.issue_reset_code("nobody@example.com", [account],
                                       box, NOW) != "" or box:
                return False
            code = module.issue_reset_code(" SAM@example.com", [account],
                                           box, NOW)
        except Exception:
            return False
        want = {"id": "C1", "code": expected, "email": SAM,
                "expires": EXPIRES, "used": False}
        if code != expected or box != [want]:
            return False
    return True


def suite_passes(module):
    """True if the module gives the expected result for every case."""
    return reset_cases_pass(module) and issue_cases_pass(module)


def run_mutants(mutants=MUTANTS):
    """Return a list of (operator, new text, killed?) for every mutant."""
    results = []
    for operator, old, new in mutants:
        killed = not suite_passes(load_module(old, new))
        results.append((operator, new, killed))
    return results


class TestResetMutation(unittest.TestCase):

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