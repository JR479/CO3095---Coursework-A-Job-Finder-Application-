"""BLACK-BOX TEST: BOUNDARY VALUE ANALYSIS for US03 complete_password_reset.
Technique: boundary value analysis. Tests sit just below, on and just
above each edge: the code length of 6, the expiry time (also across an
hour and a day), the password length of 8, the character types, the
new password against the old one, and the confirmation. B = boundary."""
import unittest
from unittest import mock

from jobfinder import accounts

NOW = "2026-12-14 09:10"
SAM = "sam@example.com"
DONE = "Password changed. You can now sign in"
FORMAT = "Error: a reset code is 6 digits"
UNKNOWN = "Error: that reset code is not recognised"
EXPIRED = "Error: that reset code has expired, ask for a new one"
WEAK = ("Error: the password needs 8 characters with a capital, a small "
        "letter and a number")
SAME = "Error: the new password is the same as the old one"
MISMATCH = "Error: the two passwords do not match"
WRONG_ACCOUNT = "Error: that reset code was sent to a different account"


def make_codes(code="123456", expires="2026-12-14 09:30"):
    return [{"id": "C1", "code": code, "email": SAM,
             "expires": expires, "used": False}]


def reset(code="123456", email=SAM, new="Maple2026", confirm=None,
          now=NOW, codes=None):
    sam = {"id": "U1", "name": "Sam", "email": SAM,
           "password": "Leicester1", "failed_attempts": 0,
           "locked_until": ""}
    codes = make_codes() if codes is None else codes
    confirm = new if confirm is None else confirm
    with mock.patch("jobfinder.accounts.save_record", return_value=True):
        message = accounts.complete_password_reset(
            email, code, new, confirm, [sam], codes, now)
    return message


class TestCodeLength(unittest.TestCase):
    """B1 to B9: the code must be exactly 6 digits."""

    def test_b1_empty(self):
        self.assertEqual(reset(code=""), FORMAT)

    def test_b2_one_digit(self):
        self.assertEqual(reset(code="1"), FORMAT)

    def test_b3_five_digits_just_below(self):
        self.assertEqual(reset(code="12345"), FORMAT)

    def test_b4_six_digits_on_the_edge(self):
        self.assertEqual(reset(code="123456"), DONE)

    def test_b5_seven_digits_just_above(self):
        self.assertEqual(reset(code="1234567"), FORMAT)

    def test_b6_very_long(self):
        self.assertEqual(reset(code="1" * 200), FORMAT)

    def test_b7_six_characters_one_is_a_letter(self):
        self.assertEqual(reset(code="12345a"), FORMAT)

    def test_b8_six_characters_with_a_space(self):
        self.assertEqual(reset(code=" 12345"), FORMAT)

    def test_b9_six_digits_with_leading_zeros(self):
        codes = make_codes(code="000000")
        self.assertEqual(reset(code="000000", codes=codes), DONE)


class TestMailbox(unittest.TestCase):
    """B10 to B14: how many records the mailbox holds."""

    def test_b10_empty_mailbox(self):
        self.assertEqual(reset(codes=[]), UNKNOWN)

    def test_b11_one_record_no_match(self):
        self.assertEqual(reset(code="654321"), UNKNOWN)

    def test_b12_code_one_digit_different(self):
        self.assertEqual(reset(code="123457"), UNKNOWN)

    def test_b13_match_on_the_last_of_many(self):
        codes = [{"id": "C%d" % i, "code": "%06d" % i, "email": SAM,
                  "expires": "2026-12-14 09:30", "used": False}
                 for i in range(1, 100)]
        codes.append({"id": "C100", "code": "123456", "email": SAM,
                      "expires": "2026-12-14 09:30", "used": False})
        self.assertEqual(reset(codes=codes), DONE)
        self.assertTrue(codes[-1]["used"])

    def test_b14_newest_of_two_same_codes_is_used(self):
        codes = make_codes() + [{"id": "C2", "code": "123456",
                                 "email": SAM,
                                 "expires": "2026-12-14 09:05",
                                 "used": False}]
        # the newest record has expired, so the reset is refused
        self.assertEqual(reset(codes=codes), EXPIRED)


class TestExpiryTime(unittest.TestCase):
    """B15 to B23: the code runs until its expiry time (inclusive)."""

    def at(self, expires, now):
        return reset(codes=make_codes(expires=expires), now=now)

    def test_b15_one_minute_before_expiry(self):
        self.assertEqual(self.at("2026-12-14 09:30", "2026-12-14 09:29"),
                         DONE)

    def test_b16_exactly_at_expiry_still_works(self):
        self.assertEqual(self.at("2026-12-14 09:30", "2026-12-14 09:30"),
                         DONE)

    def test_b17_one_minute_after_expiry(self):
        self.assertEqual(self.at("2026-12-14 09:30", "2026-12-14 09:31"),
                         EXPIRED)

    def test_b18_hour_one_minute_before(self):
        self.assertEqual(self.at("2026-12-14 10:00", "2026-12-14 09:59"),
                         DONE)

    def test_b19_hour_exactly(self):
        self.assertEqual(self.at("2026-12-14 10:00", "2026-12-14 10:00"),
                         DONE)

    def test_b20_hour_one_minute_after(self):
        self.assertEqual(self.at("2026-12-14 10:00", "2026-12-14 10:01"),
                         EXPIRED)

    def test_b21_day_before_midnight(self):
        self.assertEqual(self.at("2026-12-15 00:10", "2026-12-14 23:59"),
                         DONE)

    def test_b22_day_exactly(self):
        self.assertEqual(self.at("2026-12-15 00:10", "2026-12-15 00:10"),
                         DONE)

    def test_b23_day_one_minute_after(self):
        self.assertEqual(self.at("2026-12-15 00:10", "2026-12-15 00:11"),
                         EXPIRED)


class TestNewPassword(unittest.TestCase):
    """B24 to B35: length 8 and the three character types."""

    def test_b24_empty(self):
        self.assertEqual(reset(new=""), WEAK)

    def test_b25_seven_characters_just_below(self):
        self.assertEqual(reset(new="Maple20"), WEAK)

    def test_b26_eight_characters_on_the_edge(self):
        self.assertEqual(reset(new="Maple202"), DONE)

    def test_b27_nine_characters_just_above(self):
        self.assertEqual(reset(new="Maple2026"), DONE)

    def test_b28_very_long(self):
        self.assertEqual(reset(new="Ab1" + "x" * 197), DONE)

    def test_b29_exactly_one_of_each_type(self):
        self.assertEqual(reset(new="Axxxxxx1"), DONE)

    def test_b30_no_capital(self):
        self.assertEqual(reset(new="maple2026"), WEAK)

    def test_b31_no_small_letter(self):
        self.assertEqual(reset(new="MAPLE2026"), WEAK)

    def test_b32_no_number(self):
        self.assertEqual(reset(new="MapleSyrup"), WEAK)

    def test_b33_only_one_capital_short_and_no_number(self):
        self.assertEqual(reset(new="Aaaaaaa"), WEAK)

    def test_b34_eight_spaces_is_not_strong(self):
        self.assertEqual(reset(new=" " * 8), WEAK)

    def test_b35_symbols_do_not_count_as_a_type(self):
        self.assertEqual(reset(new="Maple!!!!"), WEAK)


class TestAgainstOldPassword(unittest.TestCase):
    """B36 to B39: the new password against the old one, Leicester1."""

    def test_b36_exactly_the_old_password(self):
        self.assertEqual(reset(new="Leicester1"), SAME)

    def test_b37_one_character_different(self):
        self.assertEqual(reset(new="Leicester2"), DONE)

    def test_b38_one_letter_in_other_case(self):
        self.assertEqual(reset(new="LEicester1"), DONE)

    def test_b39_old_password_with_a_space_added(self):
        self.assertEqual(reset(new="Leicester1 "), DONE)


class TestConfirmation(unittest.TestCase):
    """B40 to B43: the confirmation against the new password."""

    def test_b40_one_character_different(self):
        self.assertEqual(reset(new="Maple2026", confirm="Maple2027"),
                         MISMATCH)

    def test_b41_one_letter_in_other_case(self):
        self.assertEqual(reset(new="Maple2026", confirm="maple2026"),
                         MISMATCH)

    def test_b42_trailing_space(self):
        self.assertEqual(reset(new="Maple2026", confirm="Maple2026 "),
                         MISMATCH)

    def test_b43_empty_confirmation(self):
        self.assertEqual(reset(new="Maple2026", confirm=""), MISMATCH)


class TestEmail(unittest.TestCase):
    """B44 to B47: empty and one-off emails."""

    def test_b44_empty_email(self):
        self.assertEqual(reset(email=""), WRONG_ACCOUNT)

    def test_b45_spaces_only(self):
        self.assertEqual(reset(email="   "), WRONG_ACCOUNT)

    def test_b46_one_character_short(self):
        self.assertEqual(reset(email="sam@example.co"), WRONG_ACCOUNT)

    def test_b47_code_sent_to_an_email_one_character_different(self):
        codes = make_codes()
        codes[0]["email"] = "sam@example.co"
        self.assertEqual(reset(codes=codes), WRONG_ACCOUNT)


if __name__ == "__main__":
    unittest.main()