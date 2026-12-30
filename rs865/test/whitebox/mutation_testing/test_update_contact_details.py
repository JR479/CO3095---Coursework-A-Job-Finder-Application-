"""WHITE-BOX TEST: MUTATION TESTING for US05 update_contact_details.
Technique: mutation testing. Small faults (mutants) are put into a copy
of the code using mutation operators. A mutant is killed if the test
cases give a different result for it.
Mutation score = killed mutants / total mutants (equivalent mutants,
which cannot change the result, are listed apart and not counted).
ROR changes a comparison, COR changes and/or, UOI adds or removes `not`,
SVR changes a value, SDL deletes a statement.
To print the score:
python -m rs865.test.whitebox.mutation_testing.test_update_contact_details"""
import copy
import types
import unittest
from pathlib import Path

from jobfinder import accounts

NOW = "2026-12-14 09:00"
EXPIRES = "2026-12-14 09:30"
LATE = "2026-12-14 09:31"
SAM = "sam@example.com"
PRIYA = "priya@example.com"
NEW = "sam.new@example.com"
CODE = "123456"
BAD_PHONE = "Error: the phone number should be 10 to 15 digits"
BAD_EMAIL = "Error: that does not look like an email address"
TAKEN = "Error: another account already uses that email"
SENT = ("A confirmation code has been sent to sam.new@example.com. Enter "
        "it to finish the change")
EXPIRED = "Error: the confirmation code has expired, please start again"
WRONG = "Error: the confirmation code is not correct"
CHANGED = "Error: your profile was changed after you started editing"
NO_ACCOUNT = "Error: the account for this profile could not be found"
NOT_SAVED = "Error: your contact details could not be saved"
UPDATED = "Contact details updated"
EMAIL_UPDATED = "Contact details and sign-in email updated"


def make_state(waiting_for="", revision=4, account_email=SAM):
    """The stored data. waiting_for = email a code was already sent to."""
    pending = {}
    if waiting_for != "":
        pending = {"email": waiting_for, "code": CODE, "expires": EXPIRES}
    return {"profile": {"id": "P1", "email": SAM, "phone": "07700900123",
                        "postcode": "LE1 7RH", "revision": revision},
            "accounts": [{"id": "U1", "email": account_email},
                         {"id": "U2", "email": PRIYA}],
            "pending": pending}


def stored(email, phone="07700900999", postcode="LE2 1AA"):
    """The data expected after a successful update."""
    state = make_state(account_email=email)
    state["profile"].update(email=email, phone=phone, postcode=postcode,
                            revision=5)
    return state


CODE_SENT = make_state()
CODE_SENT["pending"] = {"email": NEW, "code": "549999", "expires": EXPIRES}
GONE = "gone@example.com"

# (stored data, inputs that differ from the usual ones, expected message,
#  data afterwards). None = the same as before the call.
CASES = [
    (make_state(), {}, UPDATED, stored(SAM)),
    (make_state(), {"email": " SAM@Example.com "}, UPDATED, stored(SAM)),
    (make_state(), {"phone": " +44 7700 900999 "}, UPDATED,
     stored(SAM, phone="+44 7700 900999")),
    (make_state(), {"phone": "1" * 10, "postcode": " le2 1aa "}, UPDATED,
     stored(SAM, phone="1" * 10)),
    (make_state(), {"phone": "1" * 15}, UPDATED,
     stored(SAM, phone="1" * 15)),
    (make_state(), {"phone": "+" + "1" * 10}, UPDATED,
     stored(SAM, phone="+" + "1" * 10)),
    (make_state(), {"phone": "1" * 9}, BAD_PHONE, None),
    (make_state(), {"phone": "1" * 16}, BAD_PHONE, None),
    (make_state(), {"phone": "0770090099x"}, BAD_PHONE, None),
    (make_state(), {"email": "sam"}, BAD_EMAIL, None),
    (make_state(), {"email": PRIYA}, TAKEN, None),
    (make_state(), {"email": NEW}, SENT, CODE_SENT),
    (make_state("old@example.com"), {"email": NEW, "code": CODE}, SENT,
     CODE_SENT),
    (make_state(NEW), {"email": NEW, "code": CODE}, EMAIL_UPDATED,
     stored(NEW)),
    (make_state(NEW), {"email": NEW, "code": CODE, "now": EXPIRES},
     EMAIL_UPDATED, stored(NEW)),
    (make_state(NEW), {"email": NEW, "code": CODE, "now": LATE}, EXPIRED,
     make_state()),
    (make_state(NEW), {"email": NEW, "code": "654321"}, WRONG, None),
    (make_state(revision=3), {}, CHANGED, None),
    (make_state(revision=5), {}, CHANGED, None),
    (make_state(account_email=GONE), {}, NO_ACCOUNT, None),
    (make_state(NEW), {"email": NEW, "code": CODE, "fails": "profiles"},
     NOT_SAVED, None),
    (make_state(NEW), {"email": NEW, "code": CODE, "fails": "accounts"},
     NOT_SAVED, None),
]

# (operator, old text in the code, new text)
MUTANTS = [
    # helper _is_valid_phone
    ("SVR", 'digits = "".join(phone.split(" "))', 'digits = phone'),
    ("UOI", 'if digits.startswith("+"):', 'if not digits.startswith("+"):'),
    ("SDL", 'digits = digits[1:]', 'pass'),
    ("SVR", 'digits = digits[1:]', 'digits = digits[2:]'),
    ("COR", 'digits.isdigit() and 10 <=', 'digits.isdigit() or 10 <='),
    ("ROR", '10 <= len(digits)', '10 < len(digits)'),
    ("SVR", '10 <= len(digits)', '9 <= len(digits)'),
    ("ROR", 'len(digits) <= 15', 'len(digits) < 15'),
    ("SVR", 'len(digits) <= 15', 'len(digits) <= 16'),
    # tidying the email
    ("SDL", 'new_email = new_email.strip().lower()', 'pass'),
    ("SVR", 'new_email = new_email.strip().lower()',
     'new_email = new_email.lower()'),
    # decisions 1 to 4
    ("UOI", 'if not _is_valid_phone(', 'if _is_valid_phone('),
    ("UOI", 'if not is_valid_email(new_email)',
     'if is_valid_email(new_email)'),
    ("ROR", 'if new_email == profile["email"]:',
     'if new_email != profile["email"]:'),
    ("ROR", 'elif find_account(accounts, new_email) is not None:',
     'elif find_account(accounts, new_email) is None:'),
    # decision 5: sending a code
    ("ROR", 'pending_code.get("email", "") != new_email',
     'pending_code.get("email", "") == new_email'),
    ("SDL", 'pending_code["email"] = new_email\n', 'pass\n'),
    ("SVR", 'pending_code["code"] = str(random.randint(100000,',
     'pending_code["code"] = str(random.randint(10000,'),
    ("SVR", 'pending_code["expires"] = add_minutes(now, CODE_MINUTES)',
     'pending_code["expires"] = add_minutes(now, 31)'),
    # decisions 6 and 7
    ("ROR", 'now > pending_code["expires"]', 'now >= pending_code["expires"]'),
    ("ROR", 'now > pending_code["expires"]', 'now < pending_code["expires"]'),
    ("SDL", 'pending_code.clear()\n        return "Error: the confirmation',
     'return "Error: the confirmation'),
    ("ROR", 'code != pending_code["code"]', 'code == pending_code["code"]'),
    # decisions 8 and 8b
    ("ROR", 'profile["revision"] != started_revision',
     'profile["revision"] == started_revision'),
    ("ROR", 'profile["revision"] != started_revision',
     'profile["revision"] > started_revision'),
    ("ROR", 'profile["revision"] != started_revision',
     'profile["revision"] < started_revision'),
    ("ROR", 'if account is None:\n        return "Error: the account for',
     'if account is not None:\n        return "Error: the account for'),
    # storing the details
    ("SDL", 'profile_backup = dict(profile)', 'profile_backup = profile'),
    ("SDL", 'account_backup = dict(account)', 'account_backup = account'),
    ("SDL", 'profile["phone"] = new_phone.strip()', 'pass'),
    ("SVR", 'profile["phone"] = new_phone.strip()',
     'profile["phone"] = new_phone'),
    ("SDL", 'profile["postcode"] = new_postcode.strip().upper()', 'pass'),
    ("SVR", 'new_postcode.strip().upper()', 'new_postcode.upper()'),
    ("SVR", 'new_postcode.strip().upper()', 'new_postcode.strip()'),
    ("SDL", 'profile["email"] = new_email', 'pass'),
    ("SVR", 'profile["email"] = new_email\n    profile["revision"] = '
     'profile["revision"] + 1',
     'profile["email"] = new_email\n    profile["revision"] = '
     'profile["revision"] + 2'),
    ("SDL", '    account["email"] = new_email', '    pass'),
    # decision 9
    ("COR", 'and save_record("accounts", account)):',
     'or save_record("accounts", account)):'),
    ("UOI", 'if not (save_record("profiles", profile)',
     'if (save_record("profiles", profile)'),
    ("SDL", '_restore(profile, profile_backup)', 'pass'),
    ("SDL", '_restore(account, account_backup)', 'pass'),
    ("SDL", 'pending_code.clear()\n    return message', 'return message'),
]

# Changes that cannot alter the result of any input (equivalent mutants).
EQUIVALENT = [
    # new_email has passed the email check, so it is never "" or "x"
    ("SVR", 'pending_code.get("email", "") != new_email',
     'pending_code.get("email", "x") != new_email'),
    # the same copy made in another way
    ("SVR", 'profile_backup = dict(profile)',
     'profile_backup = profile.copy()'),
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
    # a fixed "random" code: the middle of the two limits
    module.random = types.SimpleNamespace(
        randint=lambda low, high: (low + high) // 2)
    return module


def suite_passes(module):
    """True if the module gives the expected result for every case."""
    for before, changes, expected, after in CASES:
        state = copy.deepcopy(before)
        inputs = {"phone": "07700900999", "postcode": "LE2 1AA",
                  "email": SAM, "code": "", "now": NOW, "fails": ""}
        inputs.update(changes)
        module.save_record = (lambda name, record, fails=inputs["fails"]:
                              name != fails)
        try:
            message = module.update_contact_details(
                state["profile"], inputs["phone"], inputs["postcode"],
                inputs["email"], inputs["code"], 4, state["accounts"],
                state["pending"], inputs["now"])
        except Exception:        # a mutant that crashes is also killed
            return False
        if message != expected or state != (before if after is None
                                            else after):
            return False
    return True


def run_mutants(mutants=MUTANTS):
    """Return a list of (operator, new text, killed?) for every mutant."""
    results = []
    for operator, old, new in mutants:
        killed = not suite_passes(load_module(old, new))
        results.append((operator, new, killed))
    return results


class TestContactMutation(unittest.TestCase):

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
