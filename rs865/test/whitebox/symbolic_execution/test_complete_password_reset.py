"""WHITE-BOX TESTING: SYMBOLIC EXECUTION for US03 complete_password_reset.

Technique: symbolic execution (research component).
Instead of running the function on real values, run it on SYMBOLS:
    e = email, c = code, n = new password, m = confirm password,
    t = now, s = whether the save works,
    r = the newest mailbox record with code c (r.email, r.exp, r.used),
    and for the account found for e:  w = its password.
At every `if` the run splits in two. Each branch adds a condition to the
PATH CONDITION (PC) of that path. When a path reaches a `return`, the PC
describes every input that follows that path. Solving the PC gives a real
input that reaches that return. A PC with no solution is an INFEASIBLE
path: the solver prunes it and no test exists for it.

"""
import unittest
from unittest import mock

from jobfinder import accounts

NOW = "2026-12-14 09:00"
EXPIRES = "2026-12-14 09:30"
SAM = "sam@example.com"
PRIYA = "priya@example.com"


def strong(password):
    return (len(password) >= 8 and any(ch.isupper() for ch in password)
            and any(ch.islower() for ch in password)
            and any(ch.isdigit() for ch in password))


def predicates(email, code, new, confirm, account, records, now, saves):
    """Work out P1 to P9 from the inputs alone (not from the function)."""
    matching = [r for r in records if r["code"] == code]
    record = matching[-1] if matching else None
    found = account if email.strip().lower() == account["email"] else None
    values = {
        "P1a": len(code) != 6,
        "P1b": not code.isdigit(),
        "P2": record is None,
        "P3a": found is None,
        "P3b": record is not None and found is not None
               and record["email"] != found["email"],
        "P4": record is not None and record["used"],
        "P5": record is not None and now > record["expires"],
        "P6": not strong(new),
        "P7": new == account["password"],
        "P8": new != confirm,
        "P9": not saves,
    }
    return values


def make_account(**changes):
    account = {"id": "U1", "name": "Sam", "email": SAM,
               "password": "Leicester1", "failed_attempts": 2,
               "locked_until": "2026-12-14 09:15"}
    account.update(changes)
    return account


def make_record(**changes):
    record = {"id": "C1", "code": "123456", "email": SAM,
              "expires": EXPIRES, "used": False}
    record.update(changes)
    return record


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

# (leaf, email, code, new, confirm, record changes, now, save works?,
#  expected message, {predicate: required value} for this path condition)
PATHS = [
    ("L1a", SAM, "12345", "Maple2026", "Maple2026", {}, NOW, True, FORMAT,
     {"P1a": True}),
    ("L1b", SAM, "12345a", "Maple2026", "Maple2026", {}, NOW, True, FORMAT,
     {"P1a": False, "P1b": True}),
    ("L2", SAM, "999999", "Maple2026", "Maple2026", {}, NOW, True, UNKNOWN,
     {"P1a": False, "P1b": False, "P2": True}),
    ("L3a", "nobody@example.com", "123456", "Maple2026", "Maple2026", {},
     NOW, True, DIFFERENT,
     {"P1a": False, "P1b": False, "P2": False, "P3a": True}),
    ("L3b", SAM, "123456", "Maple2026", "Maple2026", {"email": PRIYA},
     NOW, True, DIFFERENT,
     {"P2": False, "P3a": False, "P3b": True}),
    ("L4", SAM, "123456", "Maple2026", "Maple2026", {"used": True}, NOW,
     True, USED,
     {"P2": False, "P3a": False, "P3b": False, "P4": True}),
    ("L5", SAM, "123456", "Maple2026", "Maple2026", {}, "2026-12-14 09:31",
     True, EXPIRED,
     {"P3b": False, "P4": False, "P5": True}),
    ("L6", SAM, "123456", "maple2026", "maple2026", {}, NOW, True, WEAK,
     {"P4": False, "P5": False, "P6": True}),
    ("L7", SAM, "123456", "Leicester1", "Leicester1", {}, NOW, True, SAME,
     {"P5": False, "P6": False, "P7": True}),
    ("L8", SAM, "123456", "Maple2026", "Maple2027", {}, NOW, True,
     MISMATCH,
     {"P6": False, "P7": False, "P8": True}),
    ("L9", SAM, "123456", "Maple2026", "Maple2026", {}, NOW, False,
     NOT_SAVED,
     {"P7": False, "P8": False, "P9": True}),
    ("L10", SAM, "123456", "Maple2026", "Maple2026", {}, NOW, True, OK,
     {"P1a": False, "P1b": False, "P2": False, "P3a": False,
      "P3b": False, "P4": False, "P5": False, "P6": False, "P7": False,
      "P8": False, "P9": False}),
]


class TestResetSymbolicExecution(unittest.TestCase):

    def call(self, email, code, new, confirm, account, record, now, saves):
        with mock.patch("jobfinder.accounts.save_record",
                        return_value=saves):
            return accounts.complete_password_reset(
                email, code, new, confirm, [account], [record], now)

    def run_path(self, leaf):
        row = [r for r in PATHS if r[0] == leaf][0]
        (_, email, code, new, confirm, changes, now, saves, expected,
         pc) = row
        account = make_account()
        record = make_record(**changes)
        # the solved inputs must satisfy this leaf's path condition
        values = predicates(email, code, new, confirm, account, [record],
                            now, saves)
        for name, wanted in pc.items():
            self.assertEqual(values[name], wanted, (leaf, name))
        self.assertEqual(
            self.call(email, code, new, confirm, account, record, now,
                      saves), expected)

    def test_path_L1a_PC1a(self):
        self.run_path("L1a")

    def test_path_L1b_PC1b(self):
        self.run_path("L1b")

    def test_path_L2_PC2(self):
        self.run_path("L2")

    def test_path_L3a_PC3a(self):
        self.run_path("L3a")

    def test_path_L3b_PC3b(self):
        self.run_path("L3b")

    def test_path_L4_PC4(self):
        self.run_path("L4")

    def test_path_L5_PC5(self):
        self.run_path("L5")

    def test_path_L6_PC6(self):
        self.run_path("L6")

    def test_path_L7_PC7(self):
        self.run_path("L7")

    def test_path_L8_PC8(self):
        self.run_path("L8")

    def test_path_L9_PC9(self):
        self.run_path("L9")

    def test_path_L10_PC10(self):
        self.run_path("L10")

    def test_infeasible_P6_and_P7(self):
        # a weak password equal to the stored one gets the weak message
        account = make_account(password="maple2026")
        record = make_record()
        values = predicates(SAM, "123456", "maple2026", "maple2026",
                            account, [record], NOW, True)
        self.assertTrue(values["P6"] and values["P7"])
        self.assertEqual(
            self.call(SAM, "123456", "maple2026", "maple2026", account,
                      record, NOW, True), WEAK)

    def test_infeasible_P3b_without_an_account(self):
        # no account for the email always ends at P3a, never at P3b
        account = make_account()
        record = make_record(email=PRIYA)
        values = predicates("nobody@example.com", "123456", "Maple2026",
                            "Maple2026", account, [record], NOW, True)
        self.assertTrue(values["P3a"])
        self.assertFalse(values["P3b"])

    def test_infeasible_P1b_with_wrong_length(self):
        # P1b is only read when the length is 6, so an 8-character code
        # with letters is already stopped by P1a
        self.assertEqual(
            self.call(SAM, "1234abcd", "Maple2026", "Maple2026",
                      make_account(), make_record(), NOW, True), FORMAT)


if __name__ == "__main__":
    unittest.main()