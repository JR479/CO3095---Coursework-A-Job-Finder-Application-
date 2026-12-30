"""WHITE-BOX TEST: BRANCH COVERAGE for US05 update_contact_details.
Technique: branch coverage. Every branch must be run at least once.
Each decision has two branches: True and False (the function carries
on). Decision numbers match the comments in jobfinder/accounts.py. The
check for a missing account has no number there, so it is called 8b.
10 decisions give 20 branches, and 11 tests cover them:
    test_branch_same_email     False of 1, 2, 8, 8b, 9; True of 3
    test_branch_right_code     False of 3 to 7
    test_branch_1_true ...     True of 1, 2, 4, 5, 6, 7, 8, 8b, 9
One more test covers the True branch of the helper _is_valid_phone.
Tool: python -m coverage run --branch"""
import copy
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


class TestContactBranchCoverage(unittest.TestCase):

    def check_refused(self, message, state=None, **inputs):
        """The message is right, and nothing at all was changed."""
        state = make_state() if state is None else state
        before = copy.deepcopy(state)
        self.assertEqual(update(state, **inputs), message)
        self.assertEqual(state, before)

    def check_updated(self, message, state=None, **inputs):
        """The message is right, and the new details were stored."""
        state = make_state() if state is None else state
        self.assertEqual(update(state, **inputs), message)
        email = NEW if message == EMAIL_UPDATED else SAM
        self.assertEqual(state["profile"]["email"], email)
        self.assertEqual(state["accounts"][0]["email"], email)
        self.assertEqual(state["profile"]["revision"], 5)
        self.assertEqual(state["pending"], {})
        return state["profile"]

    def test_branch_same_email(self):
        self.check_updated(UPDATED)

    def test_branch_right_code(self):
        self.check_updated(EMAIL_UPDATED, make_state(NEW), email=NEW,
                           code=CODE)

    def test_branch_1_true(self):
        self.check_refused(BAD_PHONE, phone="12345")

    def test_branch_2_true(self):
        self.check_refused(BAD_EMAIL, email="sam")

    def test_branch_4_true(self):
        self.check_refused(TAKEN, email=PRIYA)

    def test_branch_5_true(self):
        state = make_state()
        self.assertEqual(update(state, email=NEW), SENT)
        self.assertEqual(state["pending"]["email"], NEW)

    def test_branch_6_true(self):
        state = make_state(NEW)
        self.assertEqual(update(state, email=NEW, code=CODE, now=LATE),
                         EXPIRED)
        self.assertEqual(state["pending"], {})

    def test_branch_7_true(self):
        self.check_refused(WRONG, make_state(NEW), email=NEW, code="654321")

    def test_branch_8_true(self):
        self.check_refused(CHANGED, make_state(revision=5))

    def test_branch_8b_true(self):
        self.check_refused(NO_ACCOUNT,
                           make_state(account_email="gone@example.com"))

    def test_branch_9_true(self):
        self.check_refused(NOT_SAVED, profile_saves=False)

    # Helper _is_valid_phone
    def test_branch_helper_leading_plus_true(self):
        self.check_updated(UPDATED, phone="+447700900999")


if __name__ == "__main__":
    unittest.main()
