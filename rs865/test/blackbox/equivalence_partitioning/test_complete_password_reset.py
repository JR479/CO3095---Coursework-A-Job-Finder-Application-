"""BLACK-BOX TEST: EQUIVALENCE PARTITIONING for US03 complete_password_reset.
Technique: equivalence partitioning. Inputs are split into classes that
the function treats the same. One test per class, and only one input is
invalid at a time. V = valid class, I = invalid class."""
import unittest
from unittest import mock

from jobfinder import accounts

NOW = "2026-12-14 09:10"
EXPIRES = "2026-12-14 09:30"
SAM = "sam@example.com"
DONE = "Password changed. You can now sign in"
WEAK = ("Error: the password needs 8 characters with a capital, a small "
        "letter and a number")


def make_codes():
    return [{"id": "C1", "code": "123456", "email": SAM,
             "expires": EXPIRES, "used": False}]


def reset(code="123456", email=SAM, new="Maple2026", confirm=None,
          now=NOW, codes=None, saves=True, **account_changes):
    """Call complete_password_reset and return what the tests look at."""
    sam = {"id": "U1", "name": "Sam", "email": SAM,
           "password": "Leicester1", "failed_attempts": 0,
           "locked_until": ""}
    sam.update(account_changes)
    priya = {"id": "U2", "name": "Priya", "email": "priya@example.com",
             "password": "Leicester1", "failed_attempts": 0,
             "locked_until": ""}
    codes = make_codes() if codes is None else codes
    confirm = new if confirm is None else confirm
    with mock.patch("jobfinder.accounts.save_record", return_value=saves):
        message = accounts.complete_password_reset(
            email, code, new, confirm, [sam, priya], codes, now)
    return message, sam, codes


class TestResetEquivalencePartitioning(unittest.TestCase):

    # ----- valid classes -----

    def test_v1_correct_code_and_new_password(self):
        message, sam, codes = reset()
        self.assertEqual(message, DONE)
        self.assertEqual(sam["password"], "Maple2026")
        self.assertTrue(codes[0]["used"])

    def test_v2_lockout_is_cleared(self):
        _, sam, _ = reset(failed_attempts=3,
                          locked_until="2026-12-14 09:15")
        self.assertEqual(sam["failed_attempts"], 0)
        self.assertEqual(sam["locked_until"], "")

    def test_v3_email_in_other_letter_case_and_spaces(self):
        self.assertEqual(reset(email="  SAM@Example.COM ")[0], DONE)

    def test_v4_newest_record_with_the_same_code_is_used(self):
        codes = [{"id": "C1", "code": "123456",
                  "email": "priya@example.com", "expires": EXPIRES,
                  "used": False},
                 {"id": "C2", "code": "123456", "email": SAM,
                  "expires": EXPIRES, "used": False}]
        message, _, codes = reset(codes=codes)
        self.assertEqual(message, DONE)
        self.assertTrue(codes[1]["used"])
        self.assertFalse(codes[0]["used"])

    # ----- invalid classes -----

    def test_i1_code_too_short(self):
        self.assertEqual(reset(code="12345")[0],
                         "Error: a reset code is 6 digits")

    def test_i2_code_too_long(self):
        self.assertEqual(reset(code="1234567")[0],
                         "Error: a reset code is 6 digits")

    def test_i3_code_with_letters(self):
        self.assertEqual(reset(code="12345a")[0],
                         "Error: a reset code is 6 digits")

    def test_i4_empty_code(self):
        self.assertEqual(reset(code="")[0],
                         "Error: a reset code is 6 digits")

    def test_i5_code_not_in_the_mailbox(self):
        self.assertEqual(reset(code="654321")[0],
                         "Error: that reset code is not recognised")

    def test_i6_no_account_with_that_email(self):
        self.assertEqual(
            reset(email="nobody@example.com")[0],
            "Error: that reset code was sent to a different account")

    def test_i7_code_sent_to_another_account(self):
        self.assertEqual(
            reset(email="priya@example.com")[0],
            "Error: that reset code was sent to a different account")

    def test_i8_code_already_used(self):
        codes = make_codes()
        codes[0]["used"] = True
        self.assertEqual(reset(codes=codes)[0],
                         "Error: that reset code has already been used")

    def test_i9_code_expired(self):
        self.assertEqual(
            reset(now="2026-12-14 10:00")[0],
            "Error: that reset code has expired, ask for a new one")

    def test_i10_new_password_too_short(self):
        self.assertEqual(reset(new="Ab1")[0], WEAK)

    def test_i11_new_password_missing_a_character_type(self):
        self.assertEqual(reset(new="maple2026")[0], WEAK)

    def test_i12_new_password_same_as_old(self):
        self.assertEqual(
            reset(new="Leicester1")[0],
            "Error: the new password is the same as the old one")

    def test_i13_confirmation_differs(self):
        self.assertEqual(reset(confirm="Maple2027")[0],
                         "Error: the two passwords do not match")

    def test_i14_save_fails_and_nothing_changes(self):
        message, sam, codes = reset(saves=False, failed_attempts=2,
                                    locked_until="2026-12-14 09:15")
        self.assertEqual(message,
                         "Error: the new password could not be saved")
        self.assertEqual(sam["password"], "Leicester1")
        self.assertEqual(sam["failed_attempts"], 2)
        self.assertEqual(sam["locked_until"], "2026-12-14 09:15")
        self.assertFalse(codes[0]["used"])

    # ----- which message wins when two things are wrong -----

    def test_i15_bad_format_and_unknown_says_format(self):
        self.assertEqual(reset(code="abc")[0],
                         "Error: a reset code is 6 digits")

    def test_i16_used_and_expired_says_used(self):
        codes = make_codes()
        codes[0]["used"] = True
        self.assertEqual(reset(codes=codes, now="2026-12-14 10:00")[0],
                         "Error: that reset code has already been used")

    def test_i17_expired_and_weak_password_says_expired(self):
        self.assertEqual(
            reset(new="x", now="2026-12-14 10:00")[0],
            "Error: that reset code has expired, ask for a new one")

    def test_i18_same_as_old_and_mismatch_says_same_as_old(self):
        self.assertEqual(
            reset(new="Leicester1", confirm="other")[0],
            "Error: the new password is the same as the old one")

    def test_i19_wrong_account_and_used_says_wrong_account(self):
        codes = make_codes()
        codes[0]["used"] = True
        self.assertEqual(
            reset(email="priya@example.com", codes=codes)[0],
            "Error: that reset code was sent to a different account")


if __name__ == "__main__":
    unittest.main()