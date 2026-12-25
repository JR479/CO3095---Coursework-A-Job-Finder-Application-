"""WHITE-BOX TEST: MUTATION TESTING for US01 register_job_seeker.
Technique: mutation testing. Small faults (mutants) are put
into a copy of the code using mutation operators (ROR, COR, UOI, SVR, SDL).
A mutant is killed if the test cases give a different result for it.
Mutation score = killed mutants / total mutants."""
import types
import unittest
from pathlib import Path

from jobfinder import accounts

EXISTING = [{"id": "U1", "email": "sam@example.com"}]
LEN = "Error: the password needs at least 8 characters"
TYPE = ("Error: the password needs a capital letter, a small letter "
        "and a number")
EMAIL = "Error: that does not look like an email address"

# (name, email, password, confirm, save works, expected message)
# The last case also checks the fields of the account that is created.
CASES = [
    ("", "jo@example.com", "Maple2026", "Maple2026", True,
     "Error: please enter your name"),
    ("  ", "jo@example.com", "Maple2026", "Maple2026", True,
     "Error: please enter your name"),
    ("Jo", "bad", "Maple2026", "Maple2026", True, EMAIL),
    ("Jo", "jo@example.", "Maple2026", "Maple2026", True, EMAIL),
    ("Jo", "sam@example.com", "Maple2026", "Maple2026", True,
     "Error: an account with that email already exists"),
    ("Jo", "SAM@example.com", "Maple2026", "Maple2026", True,
     "Error: an account with that email already exists"),
    ("Jo", "jo@example.com", "Maple20", "Maple20", True, LEN),
    ("Jo", "jo@example.com", "Maple202", "Maple202", True,
     "Account created for jo@example.com"),
    ("Jo", "jo@example.com", "maple2026", "maple2026", True, TYPE),
    ("Jo", "jo@example.com", "MAPLE2026", "MAPLE2026", True, TYPE),
    ("Jo", "jo@example.com", "MapleSyrup", "MapleSyrup", True, TYPE),
    ("Jo", "maple@example.com", "Maple2026", "Maple2026", True,
     "Error: the password must not contain your email name"),
    ("Jo", "MAPLE@example.com", "Maple2026", "Maple2026", True,
     "Error: the password must not contain your email name"),
    ("Jo", "jo@example.com", "Password1", "Password1", True,
     "Error: that password is too common, choose another"),
    ("Jo", "jo@example.com", "Maple2026", "Maple2027", True,
     "Error: the two passwords do not match"),
    ("Jo", "jo@example.com", "Maple2026", "Maple2026", False,
     "Error: the account could not be saved, please try again"),
    ("  Jo Smith ", "Jo@Example.com", "Maple2026", "Maple2026", True,
     "Account created for jo@example.com"),
]

# Fields the created account must have (checked in the last case).
EXPECTED_ACCOUNT = {"id": "U2", "name": "Jo Smith", "email": "jo@example.com",
                    "role": "seeker", "verified": True, "disabled": False,
                    "failed_attempts": 0, "locked_until": ""}

# (operator, old text in the code, new text)
MUTANTS = [
    ("ROR", 'len(password) < MIN_PASSWORD_LENGTH',
     'len(password) <= MIN_PASSWORD_LENGTH'),
    ("ROR", 'len(password) < MIN_PASSWORD_LENGTH',
     'len(password) > MIN_PASSWORD_LENGTH'),
    ("ROR", 'name.strip() == ""', 'name.strip() != ""'),
    ("ROR", 'password != confirm_password', 'password == confirm_password'),
    ("UOI", 'if not is_valid_email(email):', 'if is_valid_email(email):'),
    ("UOI", 'if not has_required_characters(password):',
     'if has_required_characters(password):'),
    ("UOI", 'if not save_record("accounts", account):',
     'if save_record("accounts", account):'),
    ("COR", 'find_account(accounts, email) is not None',
     'find_account(accounts, email) is None'),
    ("COR", 'if username in password.lower():',
     'if username not in password.lower():'),
    ("SVR", 'password.lower() in blocked_passwords',
     'password in blocked_passwords'),
    ("SVR", 'email.split("@")[0].lower()', 'email.split("@")[0]'),
    ("SVR", '"email": email.lower()', '"email": email'),
    ("SVR", '"name": name.strip()', '"name": name'),
    ("SVR", 'next_id(accounts, "U")', 'next_id(accounts, "V")'),
    ("SVR", '"role": "seeker"', '"role": "recruiter"'),
    ("SVR", '"verified": True', '"verified": False'),
    ("SVR", '"disabled": False', '"disabled": True'),
    ("SDL", 'accounts.append(account)', 'pass'),
    ("SDL", 'accounts.remove(account)', 'pass'),
    ("SVR", 'return "Account created for " + account["email"]',
     'return "Account created"'),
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
    for name, email, password, confirm, saves, expected in CASES:
        existing = [dict(a) for a in EXISTING]
        module.save_record = lambda collection, record, ok=saves: ok
        try:
            message = module.register_job_seeker(
                name, email, password, confirm, existing,
                module.COMMON_PASSWORDS)
        except Exception:        # a mutant that crashes is also killed
            return False
        if message != expected:
            return False
        if not message.startswith("Account created"):
            if len(existing) != 1:
                return False
        elif len(existing) != 2:
            return False
        elif name == "  Jo Smith ":
            account = existing[-1]
            if any(account.get(k) != v for k, v in EXPECTED_ACCOUNT.items()):
                return False
    return True


def run_mutants():
    """Return a list of (operator, new text, killed?) for every mutant."""
    results = []
    for operator, old, new in MUTANTS:
        killed = not suite_passes(load_module(old, new))
        results.append((operator, new, killed))
    return results


class TestRegisterJobSeekerMutation(unittest.TestCase):

    def test_original_code_passes_every_case(self):
        self.assertTrue(suite_passes(load_module()))

    def test_every_mutant_is_killed(self):
        for operator, new, killed in run_mutants():
            with self.subTest(operator=operator, mutant=new):
                self.assertTrue(killed, "mutant survived: " + new)

    def test_mutation_score_is_at_least_85_percent(self):
        results = run_mutants()
        score = sum(1 for r in results if r[2]) / len(results)
        self.assertGreaterEqual(score, 0.85)


if __name__ == "__main__":
    for operator, new, killed in run_mutants():
        print(("KILLED  " if killed else "SURVIVED"), operator, new)
    done = run_mutants()
    print("Mutation score:", sum(1 for r in done if r[2]), "/", len(done))
    unittest.main()