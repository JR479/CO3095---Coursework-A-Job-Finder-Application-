"""BLACK-BOX TEST: CATEGORY PARTITION for US05 update_contact_details.
Technique: category partition. The categories, choices and constraints
are in update_contact_details_spec.txt. TSLgenerator turned them into 19
test frames (update_contact_details_frames.tsl). Each test below is one
frame, named by its Test Case number. Constraints used: [error],
[single], [property], [if]."""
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


class TestContactCategoryPartition(unittest.TestCase):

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

    # Frames 1 to 6: phone, postcode and email choices
    def test_frame_01_phone_with_spaces_and_a_plus(self):
        self.check_updated(UPDATED, phone="+44 7700 900999")

    def test_frame_02_phone_too_few_digits(self):
        self.check_refused(BAD_PHONE, phone="0770090")

    def test_frame_03_phone_too_many_digits(self):
        self.check_refused(BAD_PHONE, phone="07700900999077009")

    def test_frame_04_phone_with_a_letter(self):
        self.check_refused(BAD_PHONE, phone="0770090099x")

    def test_frame_05_postcode_in_small_letters(self):
        profile = self.check_updated(UPDATED, postcode=" le2 1aa ")
        self.assertEqual(profile["postcode"], "LE2 1AA")

    def test_frame_06_same_email_in_other_case(self):
        self.check_updated(UPDATED, email="SAM@EXAMPLE.COM")

    def test_frame_07_not_an_email_address(self):
        self.check_refused(BAD_EMAIL, email="sam.example.com")

    def test_frame_08_email_used_by_another_account(self):
        self.check_refused(TAKEN, email=PRIYA)

    # Frames 9 to 12: the confirmation code
    def test_frame_09_code_waiting_for_a_different_address(self):
        state = make_state("old.idea@example.com")
        self.assertEqual(update(state, email=NEW, code=CODE), SENT)
        self.assertEqual(state["pending"]["email"], NEW)

    def test_frame_10_wrong_code(self):
        self.check_refused(WRONG, make_state(NEW), email=NEW, code="654321")

    def test_frame_11_exactly_when_the_code_expires(self):
        self.check_updated(EMAIL_UPDATED, make_state(NEW), email=NEW,
                           code=CODE, now=EXPIRES)

    def test_frame_12_after_the_code_expires(self):
        state = make_state(NEW)
        self.assertEqual(update(state, email=NEW, code=CODE, now=LATE),
                         EXPIRED)
        self.assertEqual(state, make_state())

    # Frames 13 to 16: stored records and saving
    def test_frame_13_profile_changed_since_editing_began(self):
        self.check_refused(CHANGED, make_state(revision=5))

    def test_frame_14_account_missing(self):
        self.check_refused(NO_ACCOUNT,
                           make_state(account_email="gone@example.com"))

    def test_frame_15_profile_cannot_be_saved(self):
        self.check_refused(NOT_SAVED, profile_saves=False)

    def test_frame_16_account_cannot_be_saved(self):
        self.check_refused(NOT_SAVED, account_saves=False)

    # Frames 17 to 19: every choice is valid
    def test_frame_17_same_email(self):
        self.check_updated(UPDATED)

    def test_frame_18_new_email_no_code_waiting(self):
        state = make_state()
        self.assertEqual(update(state, email=NEW), SENT)
        self.assertEqual(state["pending"]["code"], CODE)
        self.assertEqual(state["profile"]["email"], SAM)

    def test_frame_19_new_email_with_the_right_code(self):
        self.check_updated(EMAIL_UPDATED, make_state(NEW), email=NEW,
                           code=CODE)


if __name__ == "__main__":
    unittest.main()
