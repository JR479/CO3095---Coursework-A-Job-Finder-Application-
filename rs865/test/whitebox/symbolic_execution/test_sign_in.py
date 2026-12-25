"""WHITE-BOX TESTING: SYMBOLIC EXECUTION for US02 sign_in.

Technique: symbolic execution (research component).
Instead of running the function on real values, run it on SYMBOLS:
    e = email, p = password, t = now, s = email already signed in,
    and for the account found for e:  d = disabled, L = locked_until,
    f = failed_attempts, w = its password, v = verified.
At every `if` the run splits in two. Each branch adds a condition to the
PATH CONDITION (PC) of that path. When a path reaches a `return`, the PC
describes every input that follows that path. Solving the PC gives a real
input that reaches that return. A PC with no solution is an INFEASIBLE
path: the solver prunes it and no test exists for it.

"""
import unittest

from jobfinder import accounts

NOW = "2026-12-14 09:00"
OLD = "2026-12-14 08:00"          # a lock that has ended
FUTURE = "2026-12-14 09:15"       # a lock still running
SAM = "sam@example.com"


def predicates(email, password, account, signed_in, now):
    """Work out P1 to P9 from the inputs alone (not from sign_in)."""
    found = account if email.strip().lower() == account["email"] else None
    reset = account["locked_until"] != ""
    count = 0 if reset else account["failed_attempts"]
    return {
        "P1": found is None,
        "P2": account["disabled"],
        "P3": account["locked_until"] != ""
              and now < account["locked_until"],
        "P4": reset,
        "P5": password != account["password"],
        "P6": count + 1 >= 3,
        "P7": not account["verified"],
        "P8": count > 0,
        "P9": signed_in not in ["", account["email"]],
    }


def make_account(**changes):
    account = {"id": "U1", "name": "Sam", "email": SAM,
               "password": "Leicester1", "role": "seeker",
               "verified": True, "disabled": False,
               "failed_attempts": 0, "locked_until": ""}
    account.update(changes)
    return account


OTHER = ("Error: priya@example.com is signed in on this computer and "
         "must sign out first")
OK = "Signed in as Sam"

# (leaf, email, password, account changes, signed in, expected message,
#  {predicate: required value} for this path condition)
PATHS = [
    ("L1", "nobody@example.com", "Leicester1", {}, "",
     "Error: there is no account with that email", {"P1": True}),
    ("L2", SAM, "Leicester1", {"disabled": True}, "",
     "Error: this account has been disabled",
     {"P1": False, "P2": True}),
    ("L3", SAM, "Leicester1", {"failed_attempts": 3, "locked_until": FUTURE},
     "", "Error: too many wrong passwords, try again after " + FUTURE,
     {"P1": False, "P2": False, "P3": True}),
    ("L4", SAM, "wrong", {"failed_attempts": 3, "locked_until": OLD}, "",
     "Error: wrong password",
     {"P3": False, "P4": True, "P5": True, "P6": False}),
    ("L5", SAM, "Leicester1", {"locked_until": OLD, "verified": False}, "",
     "Error: this email address has not been verified yet",
     {"P3": False, "P4": True, "P5": False, "P7": True}),
    ("L6", SAM, "Leicester1", {"locked_until": OLD}, "priya@example.com",
     OTHER, {"P3": False, "P4": True, "P5": False, "P7": False,
             "P8": False, "P9": True}),
    ("L7", SAM, "Leicester1", {"failed_attempts": 3, "locked_until": OLD},
     "", OK, {"P3": False, "P4": True, "P5": False, "P7": False,
              "P8": False, "P9": False}),
    ("L8", SAM, "wrong", {"failed_attempts": 2}, "",
     "Error: wrong password. The account is locked for 15 minutes",
     {"P3": False, "P4": False, "P5": True, "P6": True}),
    ("L9", SAM, "wrong", {"failed_attempts": 0}, "", "Error: wrong password",
     {"P3": False, "P4": False, "P5": True, "P6": False}),
    ("L10", SAM, "Leicester1", {"verified": False}, "",
     "Error: this email address has not been verified yet",
     {"P3": False, "P4": False, "P5": False, "P7": True}),
    ("L11", SAM, "Leicester1", {"failed_attempts": 1}, "priya@example.com",
     OTHER, {"P4": False, "P5": False, "P7": False, "P8": True,
             "P9": True}),
    ("L12", SAM, "Leicester1", {"failed_attempts": 1}, "", OK,
     {"P4": False, "P5": False, "P7": False, "P8": True, "P9": False}),
    ("L13", SAM, "Leicester1", {"failed_attempts": 0}, "priya@example.com",
     OTHER, {"P4": False, "P5": False, "P7": False, "P8": False,
             "P9": True}),
    ("L14", SAM, "Leicester1", {"failed_attempts": 0}, "", OK,
     {"P4": False, "P5": False, "P7": False, "P8": False, "P9": False}),
]


class TestSignInSymbolicExecution(unittest.TestCase):

    def run_path(self, leaf):
        row = [r for r in PATHS if r[0] == leaf][0]
        _, email, password, changes, signed_in, expected, pc = row
        account = make_account(**changes)
        # the solved inputs must satisfy this leaf's path condition
        values = predicates(email, password, account, signed_in, NOW)
        for name, wanted in pc.items():
            self.assertEqual(values[name], wanted, (leaf, name))
        session = {"email": signed_in, "role": "", "pending": {}}
        message = accounts.sign_in(email, password, [account], session, NOW)
        self.assertEqual(message, expected)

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

    def test_path_L7_PC7(self):
        self.run_path("L7")

    def test_path_L8_PC8(self):
        self.run_path("L8")

    def test_path_L9_PC9(self):
        self.run_path("L9")

    def test_path_L10_PC10(self):
        self.run_path("L10")

    def test_path_L11_PC11(self):
        self.run_path("L11")

    def test_path_L12_PC12(self):
        self.run_path("L12")

    def test_path_L13_PC13(self):
        self.run_path("L13")

    def test_path_L14_PC14(self):
        self.run_path("L14")

    def test_infeasible_P4_and_P5_and_P6(self):
        # lock cleared means count 0, so 0 + 1 >= 3 can never be true
        for failed in range(6):
            account = make_account(failed_attempts=failed,
                                   locked_until=OLD)
            values = predicates(SAM, "wrong", account, "", NOW)
            self.assertTrue(values["P4"])
            self.assertFalse(values["P6"])

    def test_infeasible_P4_and_P8(self):
        # lock cleared means count 0, so 0 > 0 can never be true
        for failed in range(6):
            account = make_account(failed_attempts=failed,
                                   locked_until=OLD)
            values = predicates(SAM, "Leicester1", account, "", NOW)
            self.assertFalse(values["P8"])


if __name__ == "__main__":
    unittest.main()