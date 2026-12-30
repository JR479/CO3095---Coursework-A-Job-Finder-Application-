"""WHITE-BOX TEST: SYMBOLIC EXECUTION for US05 update_contact_details.

Technique: symbolic execution (research component).
The function is run on SYMBOLS instead of real values:
    h = new phone, e = new email, c = code typed, t = now,
    m = the profile's email now, A = the emails of all accounts,
    w = the waiting code (w.email, w.code, w.exp),
    x = the profile's revision, y = the revision when editing began,
    s1, s2 = whether the profile and the account can be saved.
At every `if` the run splits in two, and each branch adds a condition to
the PATH CONDITION (PC). Solving a PC gives real inputs for that path. A
PC with no solution is an INFEASIBLE path.

The decisions (predicates), in order:
    P1  h is not a valid phone       P7  c != w.code
    P2  e is not a valid email       P8  x != y
    P3  e == m                       P8b m is not in A
    P4  e is in A                    P9a not s1
    P5  w.email != e                 P9b not s2
    P6  t > w.exp

SYMBOLIC TREE (T = true, F = false). P3 splits it into two routes that
both go through P8 to P9b:

    P1 --T--> L1  bad phone
     F
    P2 --T--> L2  bad email
     F
    P3 --T--> ROUTE A (same email)
     |          P8 --T--> L8A   profile changed
     |           F
     |          P8b -T--> L8bA  no account
     |           F
     |          P9a -T--> L9aA  profile not saved
     |           F
     |          P9b -T--> L9bA  account not saved
     |           F
     |               L10A  contact details updated
     F
    P4 --T--> L4  email taken
     F
    P5 --T--> L5  code sent
     F
    P6 --T--> L6  code expired
     F
    P7 --T--> L7  wrong code
     F
    ROUTE B (new email, right code)
                P8 --T--> L8B   profile changed
                 F
                P8b -T--> L8bB  no account
                 F
                P9a -T--> L9aB  profile not saved
                 F
                P9b -T--> L9bB  account not saved
                 F
                     L10B  contact details and email updated

PATH CONDITIONS AND SOLVED VALUES. A = not P1, not P2, P3.
B = not P1, not P2, not P3, not P4, not P5, not P6, not P7.
    PC1   = P1                       h = "12345"
    PC2   = not P1 and P2            e = "sam"
    PC4   = not P1 to P3 and P4      e = "priya@example.com"
    PC5   = not P1 to P4 and P5      e = new address, w = {}
    PC6   = not P1 to P5 and P6      t = 09:31, w.exp = 09:30
    PC7   = not P1 to P6 and P7      c = "654321", w.code = "123456"
    PC8A  = A and P8                 e = m, x = 5, y = 4
    PC8bA = A, not P8 and P8b        e = m, A without m
    PC9aA = A, not P8, P8b and P9a   e = m, s1 = no
    PC9bA = A, not P8 to P9a and P9b e = m, s2 = no
    PC10A = A, not P8 to P9b         e = m, x = 4, s1 = s2 = yes
    PC8B to PC10B: the same as route A, with B in place of A, so
                                     e = new address, c = w.code

16 paths. One combination is INFEASIBLE:
    P5 false with no code waiting. w = {} makes w.email empty, and e is
    never empty after P2, so P5 is always true. P6 and P7 therefore
    never read a code that does not exist.

Each test checks that the solved inputs follow the planned path, then
runs the function on them."""
import copy
import re
import unittest
from unittest import mock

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


def update(state, phone="07700900999", postcode="LE2 1AA", email=SAM,
           code="", now=NOW, profile_saves=True, account_saves=True):
    """Call the function without writing to the real data file.

    Editing always began at revision 4, and a new code is always 123456.
    """
    works = {"profiles": profile_saves, "accounts": account_saves}
    with mock.patch("jobfinder.accounts.save_record",
                    side_effect=lambda name, record: works[name]), \
            mock.patch("jobfinder.accounts.random.randint",
                       return_value=int(CODE)):
        return accounts.update_contact_details(
            state["profile"], phone, postcode, email, code, 4,
            state["accounts"], state["pending"], now)


def trace(state, phone="07700900999", email=SAM, code="", now=NOW,
          profile_saves=True, account_saves=True):
    """The decisions a run goes through, as [(name, value), ...].

    Worked out from the inputs alone (not from the function).
    """
    digits = phone.replace(" ", "")
    if digits.startswith("+"):
        digits = digits[1:]
    emails = [account["email"] for account in state["accounts"]]
    waiting = state["pending"]
    path = [("P1", not (digits.isdigit() and 10 <= len(digits) <= 15))]
    if path[-1][1]:
        return path
    path.append(("P2", re.fullmatch(r"[^@ ]+@[^@ .]+(\.[^@ .]+)+",
                                    email) is None))
    if path[-1][1]:
        return path
    path.append(("P3", email == state["profile"]["email"]))
    if not path[-1][1]:
        for name, value in [
                ("P4", email in emails),
                ("P5", waiting.get("email") != email),
                ("P6", now > waiting.get("expires", "")),
                ("P7", code != waiting.get("code"))]:
            path.append((name, value))
            if value:
                return path
    for name, value in [
            ("P8", state["profile"]["revision"] != 4),
            ("P8b", state["profile"]["email"] not in emails),
            ("P9a", not profile_saves),
            ("P9b", not account_saves)]:
        path.append((name, value))
        if value:
            return path
    return path


RIGHT = {"email": NEW, "code": CODE}
GONE = "gone@example.com"

# leaf: (stored data, inputs, expected message)
PATHS = {
    "L1": (make_state(), {"phone": "12345"}, BAD_PHONE),
    "L2": (make_state(), {"email": "sam"}, BAD_EMAIL),
    "L4": (make_state(), {"email": PRIYA}, TAKEN),
    "L5": (make_state(), {"email": NEW}, SENT),
    "L6": (make_state(NEW), dict(RIGHT, now=LATE), EXPIRED),
    "L7": (make_state(NEW), {"email": NEW, "code": "654321"}, WRONG),
    "L8A": (make_state(revision=5), {}, CHANGED),
    "L8bA": (make_state(account_email=GONE), {}, NO_ACCOUNT),
    "L9aA": (make_state(), {"profile_saves": False}, NOT_SAVED),
    "L9bA": (make_state(), {"account_saves": False}, NOT_SAVED),
    "L10A": (make_state(), {}, UPDATED),
    "L8B": (make_state(NEW, revision=5), RIGHT, CHANGED),
    "L8bB": (make_state(NEW, account_email=GONE), RIGHT, NO_ACCOUNT),
    "L9aB": (make_state(NEW), dict(RIGHT, profile_saves=False), NOT_SAVED),
    "L9bB": (make_state(NEW), dict(RIGHT, account_saves=False), NOT_SAVED),
    "L10B": (make_state(NEW), RIGHT, EMAIL_UPDATED),
}


class TestContactSymbolicExecution(unittest.TestCase):

    def run_path(self, leaf):
        state, inputs, expected = copy.deepcopy(PATHS[leaf])
        # the solved inputs must follow this leaf's path condition
        path = dict(trace(state, **inputs))
        true_ones = [name for name in path if path[name]]
        wanted = []
        if leaf.endswith("A"):
            wanted.append("P3")
        if not leaf.startswith("L10"):
            wanted.append("P" + leaf[1:].rstrip("AB"))
        self.assertEqual(true_ones, wanted, leaf)
        self.assertEqual(update(state, **inputs), expected)

    def test_path_L1_PC1(self):
        self.run_path("L1")

    def test_path_L2_PC2(self):
        self.run_path("L2")

    def test_path_L4_PC4(self):
        self.run_path("L4")

    def test_path_L5_PC5(self):
        self.run_path("L5")

    def test_path_L6_PC6(self):
        self.run_path("L6")

    def test_path_L7_PC7(self):
        self.run_path("L7")

    def test_path_L8A_PC8A(self):
        self.run_path("L8A")

    def test_path_L8bA_PC8bA(self):
        self.run_path("L8bA")

    def test_path_L9aA_PC9aA(self):
        self.run_path("L9aA")

    def test_path_L9bA_PC9bA(self):
        self.run_path("L9bA")

    def test_path_L10A_PC10A(self):
        self.run_path("L10A")

    def test_path_L8B_PC8B(self):
        self.run_path("L8B")

    def test_path_L8bB_PC8bB(self):
        self.run_path("L8bB")

    def test_path_L9aB_PC9aB(self):
        self.run_path("L9aB")

    def test_path_L9bB_PC9bB(self):
        self.run_path("L9bB")

    def test_path_L10B_PC10B(self):
        self.run_path("L10B")

    def test_infeasible_P5_false_with_no_code_waiting(self):
        for email in [NEW, "a@b.c", "x@y.org"]:
            path = trace(make_state(), email=email, code=CODE)
            self.assertEqual(path[-1], ("P5", True), email)


if __name__ == "__main__":
    unittest.main()
