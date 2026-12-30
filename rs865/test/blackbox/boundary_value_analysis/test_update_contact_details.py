"""BLACK-BOX TEST: BOUNDARY VALUE ANALYSIS for US05
update_contact_details.
Technique: boundary value analysis. Tests sit just below, on
and just above each edge: 10 and 15 phone digits, the time a code
expires, the code itself, the revision number and the shortest email.
B = boundary."""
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
SENT = ("A confirmation code has been sent to sam.new@example.com. Enter "
        "it to finish the change")
EXPIRED = "Error: the confirmation code has expired, please start again"
WRONG = "Error: the confirmation code is not correct"
CHANGED = "Error: your profile was changed after you started editing"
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


class TestContactBoundaries(unittest.TestCase):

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

    # Edge: a phone number has 10 to 15 digits
    def test_B1_phone_0_digits(self):
        self.check_refused(BAD_PHONE, phone="")

    def test_B2_phone_9_digits(self):
        self.check_refused(BAD_PHONE, phone="1" * 9)

    def test_B3_phone_10_digits(self):
        self.check_updated(UPDATED, phone="1" * 10)

    def test_B4_phone_11_digits(self):
        self.check_updated(UPDATED, phone="1" * 11)

    def test_B5_phone_14_digits(self):
        self.check_updated(UPDATED, phone="1" * 14)

    def test_B6_phone_15_digits(self):
        self.check_updated(UPDATED, phone="1" * 15)

    def test_B7_phone_16_digits(self):
        self.check_refused(BAD_PHONE, phone="1" * 16)

    def test_B8_plus_is_not_counted_as_a_digit(self):
        self.check_refused(BAD_PHONE, phone="+" + "1" * 9)
        self.check_updated(UPDATED, phone="+" + "1" * 10)
        self.check_updated(UPDATED, phone="+" + "1" * 15)
        self.check_refused(BAD_PHONE, phone="+" + "1" * 16)

    def test_B9_spaces_are_not_counted_as_digits(self):
        self.check_refused(BAD_PHONE, phone="1 " * 9)
        self.check_updated(UPDATED, phone="1 " * 10)

    def test_B10_one_plus_is_allowed_but_not_two(self):
        self.check_refused(BAD_PHONE, phone="++" + "1" * 10)

    def test_B11_only_a_plus_or_only_spaces(self):
        self.check_refused(BAD_PHONE, phone="+")
        self.check_refused(BAD_PHONE, phone=" " * 10)

    def test_B12_one_character_is_not_a_digit(self):
        self.check_refused(BAD_PHONE, phone="1" * 9 + "x")

    # Edge: the code works up to and including the minute it expires
    def test_B13_one_minute_before_expiry(self):
        self.check_updated(EMAIL_UPDATED, make_state(NEW), email=NEW,
                           code=CODE, now="2026-12-14 09:29")

    def test_B14_exactly_at_expiry(self):
        self.check_updated(EMAIL_UPDATED, make_state(NEW), email=NEW,
                           code=CODE, now=EXPIRES)

    def test_B15_one_minute_after_expiry(self):
        self.assertEqual(update(make_state(NEW), email=NEW, code=CODE,
                                now=LATE), EXPIRED)

    def test_B16_new_code_lasts_30_minutes(self):
        for now, expires in [
                ("2026-12-14 09:29", "2026-12-14 09:59"),
                ("2026-12-14 09:30", "2026-12-14 10:00"),    # next hour
                ("2026-12-14 23:29", "2026-12-14 23:59"),
                ("2026-12-14 23:30", "2026-12-15 00:00"),    # next day
                ("2026-12-31 23:45", "2027-01-01 00:15")]:   # next year
            with self.subTest(now=now):
                state = make_state()
                self.assertEqual(update(state, email=NEW, now=now), SENT)
                self.assertEqual(state["pending"]["expires"], expires)

    # Edge: the code must match exactly
    def test_B17_code_one_below_and_one_above(self):
        for code in ["123455", "123457"]:
            with self.subTest(code=code):
                self.check_refused(WRONG, make_state(NEW), email=NEW,
                                   code=code)

    def test_B18_code_empty_or_one_digit_out_in_length(self):
        for code in ["", "12345", "1234567"]:
            with self.subTest(code=code):
                self.check_refused(WRONG, make_state(NEW), email=NEW,
                                   code=code)

    # Edge: the stored revision must equal the one editing began with (4)
    def test_B19_revision_one_below(self):
        self.check_refused(CHANGED, make_state(revision=3))

    def test_B20_revision_equal(self):
        self.check_updated(UPDATED, make_state(revision=4))

    def test_B21_revision_one_above(self):
        self.check_refused(CHANGED, make_state(revision=5))

    # Edge: the shortest email that is accepted is like a@b.c
    def test_B22_shortest_email(self):
        state = make_state()
        self.assertEqual(update(state, email="a@b.c"),
                         SENT.replace(NEW, "a@b.c"))

    def test_B23_email_one_part_missing(self):
        for email in ["@b.c", "a@b", "a@.c", "a@b.", "ab.c", "a@@b.c",
                      "a b@b.c"]:
            with self.subTest(email=email):
                self.check_refused(BAD_EMAIL, email=email)

    def test_B24_email_one_letter_away_from_the_current_one(self):
        state = make_state()
        self.assertEqual(update(state, email="sams@example.com"),
                         SENT.replace(NEW, "sams@example.com"))

    # Edge: an empty postcode
    def test_B25_postcode_empty(self):
        self.assertEqual(self.check_updated(UPDATED, postcode="")
                         ["postcode"], "")


if __name__ == "__main__":
    unittest.main()
