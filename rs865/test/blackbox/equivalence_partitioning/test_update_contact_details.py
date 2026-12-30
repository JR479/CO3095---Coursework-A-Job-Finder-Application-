"""BLACK-BOX TEST: EQUIVALENCE PARTITIONING for US05
update_contact_details.
Technique: equivalence partitioning. Inputs are split into
classes that the function treats the same. One test per class, and only
one input is invalid at a time. V = valid class, I = invalid class."""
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


class TestContactValidClasses(unittest.TestCase):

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

    def test_V1_same_email_new_phone_and_postcode(self):
        profile = self.check_updated(UPDATED)
        self.assertEqual(profile["phone"], "07700900999")
        self.assertEqual(profile["postcode"], "LE2 1AA")

    def test_V2_new_email_sends_a_code_and_changes_nothing_yet(self):
        state = make_state()
        self.assertEqual(update(state, email=NEW), SENT)
        self.assertEqual(state["pending"], {"email": NEW, "code": CODE,
                                            "expires": EXPIRES})
        self.assertEqual(state["profile"], make_state()["profile"])
        self.assertEqual(state["accounts"], make_state()["accounts"])

    def test_V3_new_email_with_the_right_code(self):
        profile = self.check_updated(EMAIL_UPDATED, make_state(NEW),
                                     email=NEW, code=CODE)
        self.assertEqual(profile["phone"], "07700900999")

    def test_V4_phone_with_spaces(self):
        profile = self.check_updated(UPDATED, phone="07700 900 999")
        self.assertEqual(profile["phone"], "07700 900 999")

    def test_V5_phone_with_a_leading_plus(self):
        profile = self.check_updated(UPDATED, phone="+447700900999")
        self.assertEqual(profile["phone"], "+447700900999")

    def test_V6_postcode_in_small_letters_is_tidied(self):
        profile = self.check_updated(UPDATED, postcode=" le2 1aa ")
        self.assertEqual(profile["postcode"], "LE2 1AA")

    def test_V7_same_email_in_other_case_needs_no_code(self):
        self.check_updated(UPDATED, email=" SAM@Example.com ")

    def test_V8_code_waiting_for_a_different_email_is_replaced(self):
        state = make_state("old.idea@example.com")
        self.assertEqual(update(state, email=NEW, code=CODE), SENT)
        self.assertEqual(state["pending"]["email"], NEW)


class TestContactInvalidClasses(unittest.TestCase):

    def check_refused(self, message, state=None, **inputs):
        """The message is right, and nothing at all was changed."""
        state = make_state() if state is None else state
        before = copy.deepcopy(state)
        self.assertEqual(update(state, **inputs), message)
        self.assertEqual(state, before)

    def test_I1_phone_too_short(self):
        self.check_refused(BAD_PHONE, phone="0770090")

    def test_I2_phone_too_long(self):
        self.check_refused(BAD_PHONE, phone="07700900999077009")

    def test_I3_phone_with_letters(self):
        self.check_refused(BAD_PHONE, phone="07700900abc")

    def test_I4_phone_empty(self):
        self.check_refused(BAD_PHONE, phone="")

    def test_I5_phone_plus_not_at_the_start(self):
        self.check_refused(BAD_PHONE, phone="07700+900999")

    def test_I6_email_without_an_at_sign(self):
        self.check_refused(BAD_EMAIL, email="sam.example.com")

    def test_I7_email_empty(self):
        self.check_refused(BAD_EMAIL, email="")

    def test_I8_email_of_another_account(self):
        self.check_refused(TAKEN, email=PRIYA)

    def test_I9_wrong_code(self):
        self.check_refused(WRONG, make_state(NEW), email=NEW, code="654321")

    def test_I10_expired_code_is_thrown_away(self):
        state = make_state(NEW)
        self.assertEqual(update(state, email=NEW, code=CODE, now=LATE),
                         EXPIRED)
        self.assertEqual(state, make_state())

    def test_I11_profile_changed_since_editing_began(self):
        self.check_refused(CHANGED, make_state(revision=5))

    def test_I12_account_missing(self):
        self.check_refused(NO_ACCOUNT,
                           make_state(account_email="gone@example.com"))

    def test_I13_profile_cannot_be_saved(self):
        self.check_refused(NOT_SAVED, profile_saves=False)

    def test_I14_account_cannot_be_saved(self):
        self.check_refused(NOT_SAVED, make_state(NEW), email=NEW, code=CODE,
                           account_saves=False)


class TestContactWhichMessageWins(unittest.TestCase):
    """Two invalid classes at once: the earlier check answers."""

    def check_refused(self, message, state=None, **inputs):
        """The message is right, and nothing at all was changed."""
        state = make_state() if state is None else state
        before = copy.deepcopy(state)
        self.assertEqual(update(state, **inputs), message)
        self.assertEqual(state, before)

    def test_bad_phone_before_bad_email(self):
        self.check_refused(BAD_PHONE, phone="1", email="sam")

    def test_bad_phone_before_sending_a_code(self):
        self.check_refused(BAD_PHONE, phone="1", email=NEW)

    def test_expired_before_wrong_code(self):
        self.assertEqual(update(make_state(NEW), email=NEW, code="000000",
                                now=LATE), EXPIRED)

    def test_wrong_code_before_changed_profile(self):
        self.check_refused(WRONG, make_state(NEW, revision=5), email=NEW,
                           code="000000")

    def test_changed_profile_before_failed_save(self):
        self.check_refused(CHANGED, make_state(revision=5),
                           profile_saves=False)


if __name__ == "__main__":
    unittest.main()
