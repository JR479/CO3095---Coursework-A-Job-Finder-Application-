"""WHITE-BOX TEST: CONDITION TESTING for US05 update_contact_details.
Technique: condition testing. Every condition must be True at least once
and False at least once. Where a decision joins conditions with `and` or
`or`, each part is tested on its own.
Conditions in update_contact_details (jobfinder/accounts.py):
    C1  not _is_valid_phone(new_phone)
    C2  not is_valid_email(new_email)
    C3  new_email == profile email
    C4  an account already has new_email
    C5  the email waiting for a code != new_email
    C6  now > expiry time
    C7  code typed != code sent
    C8  profile revision != started_revision
    C8b the account is None
    C9a the profile is saved       joined by `and` in decision 9
    C9b the account is saved       (only checked when C9a is True)
Conditions in the helper _is_valid_phone:
    H1  starts with "+"
    H2a every character is a digit
    H2b 10 <= number of digits     joined by `and`
    H2c number of digits <= 15
Conditions in the helper is_valid_email:
    E1a a space in the email       joined by `or`
    E1b not exactly one @
    E2a nothing before the @       joined by `or`
    E2b no dot after the @
    E3a dot straight after the @   joined by `or`
    E3b dot at the end"""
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


class TestContactConditions(unittest.TestCase):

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

    # Everything valid on the two routes to success
    def test_c3_true_and_c1_c2_c8_c8b_false(self):
        self.check_updated(UPDATED)

    def test_c3_c4_c5_c6_c7_false(self):
        self.check_updated(EMAIL_UPDATED, make_state(NEW), email=NEW,
                           code=CODE)

    # Decision 1, through the parts of _is_valid_phone
    def test_c1_true_h2a_false_not_all_digits(self):
        self.check_refused(BAD_PHONE, phone="0770090099x")

    def test_c1_true_h2b_false_too_few(self):
        self.check_refused(BAD_PHONE, phone="1" * 9)

    def test_c1_true_h2c_false_too_many(self):
        self.check_refused(BAD_PHONE, phone="1" * 16)

    def test_c1_false_h1_true_leading_plus(self):
        self.check_updated(UPDATED, phone="+447700900999")

    def test_c1_false_h1_false_no_plus(self):
        self.check_updated(UPDATED, phone="07700900999")

    # Decision 2, through the parts of is_valid_email
    def test_c2_true_e1a_true_space(self):
        self.check_refused(BAD_EMAIL, email="sam new@example.com")

    def test_c2_true_e1b_true_no_at_sign(self):
        self.check_refused(BAD_EMAIL, email="sam.example.com")

    def test_c2_true_e1b_true_two_at_signs(self):
        self.check_refused(BAD_EMAIL, email="sam@@example.com")

    def test_c2_true_e2a_true_nothing_before_the_at_sign(self):
        self.check_refused(BAD_EMAIL, email="@example.com")

    def test_c2_true_e2b_true_no_dot(self):
        self.check_refused(BAD_EMAIL, email="sam@example")

    def test_c2_true_e3a_true_dot_after_the_at_sign(self):
        self.check_refused(BAD_EMAIL, email="sam@.example.com")

    def test_c2_true_e3b_true_dot_at_the_end(self):
        self.check_refused(BAD_EMAIL, email="sam@example.com.")

    # Decisions 4 to 8b
    def test_c4_true_email_taken(self):
        self.check_refused(TAKEN, email=PRIYA)

    def test_c5_true_no_code_waiting(self):
        self.assertEqual(update(make_state(), email=NEW), SENT)

    def test_c5_true_code_waiting_for_another_email(self):
        state = make_state("old.idea@example.com")
        self.assertEqual(update(state, email=NEW, code=CODE), SENT)

    def test_c6_true_after_expiry(self):
        self.assertEqual(update(make_state(NEW), email=NEW, code=CODE,
                                now=LATE), EXPIRED)

    def test_c6_false_exactly_at_expiry(self):
        self.check_updated(EMAIL_UPDATED, make_state(NEW), email=NEW,
                           code=CODE, now=EXPIRES)

    def test_c7_true_wrong_code(self):
        self.check_refused(WRONG, make_state(NEW), email=NEW, code="654321")

    def test_c8_true_stored_revision_is_higher(self):
        self.check_refused(CHANGED, make_state(revision=5))

    def test_c8_true_stored_revision_is_lower(self):
        self.check_refused(CHANGED, make_state(revision=3))

    def test_c8b_true_no_account(self):
        self.check_refused(NO_ACCOUNT,
                           make_state(account_email="gone@example.com"))

    # Decision 9: not (C9a and C9b)
    def test_c9a_false_profile_not_saved(self):
        self.check_refused(NOT_SAVED, profile_saves=False)

    def test_c9a_true_c9b_false_account_not_saved(self):
        self.check_refused(NOT_SAVED, account_saves=False)

    def test_c9a_true_c9b_true_both_saved(self):
        self.check_updated(UPDATED, profile_saves=True, account_saves=True)


if __name__ == "__main__":
    unittest.main()
