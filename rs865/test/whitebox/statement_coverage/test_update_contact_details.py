"""WHITE-BOX TEST: STATEMENT COVERAGE for US05 update_contact_details.
Technique: statement coverage. Every statement must run at least once.
Each `return` line sits behind its own `if`, so each needs its own test.
Tool: python -m coverage run"""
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


class TestContactStatementCoverage(unittest.TestCase):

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

    # Message in decision 3, and every statement that stores the details.
    def test_stmt_same_email(self):
        profile = self.check_updated(UPDATED, postcode="le2 1aa")
        self.assertEqual(profile["phone"], "07700900999")
        self.assertEqual(profile["postcode"], "LE2 1AA")

    # Message in the final else.
    def test_stmt_new_email_confirmed(self):
        self.check_updated(EMAIL_UPDATED, make_state(NEW), email=NEW,
                           code=CODE)

    # Return in decision 1.
    def test_stmt_bad_phone(self):
        self.check_refused(BAD_PHONE, phone="12345")

    # Return in decision 2.
    def test_stmt_bad_email(self):
        self.check_refused(BAD_EMAIL, email="sam")

    # Return in decision 4.
    def test_stmt_email_taken(self):
        self.check_refused(TAKEN, email=PRIYA)

    # The three lines that make a code, and the return in decision 5.
    def test_stmt_code_sent(self):
        state = make_state()
        self.assertEqual(update(state, email=NEW), SENT)
        self.assertEqual(state["pending"], {"email": NEW, "code": CODE,
                                            "expires": EXPIRES})

    # Clear the code and return in decision 6.
    def test_stmt_code_expired(self):
        state = make_state(NEW)
        self.assertEqual(update(state, email=NEW, code=CODE, now=LATE),
                         EXPIRED)
        self.assertEqual(state["pending"], {})

    # Return in decision 7.
    def test_stmt_code_wrong(self):
        self.check_refused(WRONG, make_state(NEW), email=NEW, code="654321")

    # Return in decision 8.
    def test_stmt_profile_changed(self):
        self.check_refused(CHANGED, make_state(revision=5))

    # Return for a missing account.
    def test_stmt_account_missing(self):
        self.check_refused(NO_ACCOUNT,
                           make_state(account_email="gone@example.com"))

    # The two restore calls and the return in decision 9.
    def test_stmt_save_fails_and_restores(self):
        self.check_refused(NOT_SAVED, make_state(NEW), email=NEW, code=CODE,
                           account_saves=False)

    # The line in _is_valid_phone that drops a leading plus.
    def test_stmt_helper_leading_plus(self):
        self.check_updated(UPDATED, phone="+447700900999")


if __name__ == "__main__":
    unittest.main()
