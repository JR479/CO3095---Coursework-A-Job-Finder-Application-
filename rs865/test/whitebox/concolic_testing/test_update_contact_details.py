"""WHITE-BOX TEST: CONCOLIC TESTING for US05 update_contact_details.

Technique: concolic testing (CONCrete + symbOLIC; research component).
The function is run on REAL values while the path condition is recorded.
To find a new path, one condition of an earlier run is negated, the new
conditions are solved for fresh values, and the function is run again.
Values that are not part of the change stay as they were.

The decisions, in the order the code reaches them:
    P1  the phone is not valid       P7  the code typed is wrong
    P2  the email is not valid       P8  the revision has changed
    P3  the email is the same        P8b the account is missing
    P4  the email is taken           P9a the profile is not saved
    P5  no code waits for this email P9b the account is not saved
    P6  the code has expired

Run 1 is the seed, a new phone number with the same email:
    not P1, not P2, P3, not P8, not P8b, not P9a, not P9b

    run  from  negated  solved change
    ---  ----  -------  -----------------------------------------
     1   seed  none     same email, everything valid
     2    1    P9b      the account cannot be saved
     3    1    P9a      the profile cannot be saved
     4    1    P8b      no account has the profile's email
     5    1    P8       revision = 5 (editing began at 4)
     6    1    P3       email = a new address (reaches P4 and P5)
     7    1    P2       email = "sam"
     8    1    P1       phone = "12345"
     9    6    P5       a code is waiting for it (reaches P6 and P7)
    10    6    P4       email = priya@example.com
    11    9    P7       the right code (reaches P8 to P9b)
    12    9    P6       now = 09:31, after the expiry at 09:30
    13   11    P9b      the account cannot be saved
    14   11    P9a      the profile cannot be saved
    15   11    P8b      no account has the profile's email
    16   11    P8       revision = 5

Negating P3 opened decisions that the seed never reached, which is how
the search found the confirmation code by itself: 16 runs, 16 different
paths, and nothing left to negate.

Each test checks the message, and that the path changed as planned: the
decisions before the negated one stay the same and the negated one
flips."""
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

# run: (parent run, negated decision, stored data, inputs, message)
RUNS = {
    1: (None, None, make_state(), {}, UPDATED),
    2: (1, "P9b", make_state(), {"account_saves": False}, NOT_SAVED),
    3: (1, "P9a", make_state(), {"profile_saves": False}, NOT_SAVED),
    4: (1, "P8b", make_state(account_email=GONE), {}, NO_ACCOUNT),
    5: (1, "P8", make_state(revision=5), {}, CHANGED),
    6: (1, "P3", make_state(), {"email": NEW}, SENT),
    7: (1, "P2", make_state(), {"email": "sam"}, BAD_EMAIL),
    8: (1, "P1", make_state(), {"phone": "12345"}, BAD_PHONE),
    9: (6, "P5", make_state(NEW), {"email": NEW}, WRONG),
    10: (6, "P4", make_state(), {"email": PRIYA}, TAKEN),
    11: (9, "P7", make_state(NEW), RIGHT, EMAIL_UPDATED),
    12: (9, "P6", make_state(NEW), {"email": NEW, "now": LATE}, EXPIRED),
    13: (11, "P9b", make_state(NEW), dict(RIGHT, account_saves=False),
         NOT_SAVED),
    14: (11, "P9a", make_state(NEW), dict(RIGHT, profile_saves=False),
         NOT_SAVED),
    15: (11, "P8b", make_state(NEW, account_email=GONE), RIGHT, NO_ACCOUNT),
    16: (11, "P8", make_state(NEW, revision=5), RIGHT, CHANGED),
}


def path_of(number):
    return trace(RUNS[number][2], **RUNS[number][3])


class TestContactConcolic(unittest.TestCase):

    def check_run(self, number):
        parent, negated, state, inputs, expected = RUNS[number]
        path = path_of(number)
        if parent is not None:
            before = path_of(parent)
            position = [name for name, _ in before].index(negated)
            self.assertEqual(path[:position], before[:position])
            self.assertEqual(path[position],
                             (negated, not before[position][1]))
        self.assertEqual(update(copy.deepcopy(state), **inputs), expected)

    def test_run_01_seed_same_email(self):
        self.check_run(1)
        self.assertEqual([name for name, value in path_of(1) if value],
                         ["P3"])

    def test_run_02_negate_P9b_from_run_1(self):
        self.check_run(2)

    def test_run_03_negate_P9a_from_run_1(self):
        self.check_run(3)

    def test_run_04_negate_P8b_from_run_1(self):
        self.check_run(4)

    def test_run_05_negate_P8_from_run_1(self):
        self.check_run(5)

    def test_run_06_negate_P3_from_run_1(self):
        self.check_run(6)

    def test_run_07_negate_P2_from_run_1(self):
        self.check_run(7)

    def test_run_08_negate_P1_from_run_1(self):
        self.check_run(8)

    def test_run_09_negate_P5_from_run_6(self):
        self.check_run(9)

    def test_run_10_negate_P4_from_run_6(self):
        self.check_run(10)

    def test_run_11_negate_P7_from_run_9(self):
        self.check_run(11)

    def test_run_12_negate_P6_from_run_9(self):
        self.check_run(12)

    def test_run_13_negate_P9b_from_run_11(self):
        self.check_run(13)

    def test_run_14_negate_P9a_from_run_11(self):
        self.check_run(14)

    def test_run_15_negate_P8b_from_run_11(self):
        self.check_run(15)

    def test_run_16_negate_P8_from_run_11(self):
        self.check_run(16)

    def test_sixteen_runs_reach_sixteen_paths(self):
        self.assertEqual(len({tuple(path_of(n)) for n in RUNS}), 16)


if __name__ == "__main__":
    unittest.main()
