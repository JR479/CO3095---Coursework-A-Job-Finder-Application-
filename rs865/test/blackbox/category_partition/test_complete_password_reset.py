"""BLACK-BOX TEST: CATEGORY PARTITION for US03 complete_password_reset.
Technique: category partition. The categories, choices and constraints
are in complete_password_reset_spec.txt. TSLgenerator turned them into
18 test frames (complete_password_reset_frames.tsl). Each test below is
one frame, named by its Test Case number. Constraints used: [error] and
[single]."""
import unittest
from unittest import mock

from jobfinder import accounts

NOW = "2026-12-14 09:10"
EXPIRES = "2026-12-14 09:30"
SAM = "sam@example.com"
DONE = "Password changed. You can now sign in"
WEAK = ("Error: the password needs 8 characters with a capital, a small "
        "letter and a number")


def run(code="123456", email=SAM, new="Maple2026", confirm=None, now=NOW,
        codes=None, saves=True, **account_changes):
    """Build the data a frame describes, then reset the password."""
    sam = {"id": "U1", "name": "Sam", "email": SAM,
           "password": "Leicester1", "failed_attempts": 0,
           "locked_until": ""}
    sam.update(account_changes)
    priya = {"id": "U2", "name": "Priya", "email": "priya@example.com",
             "password": "Leicester1", "failed_attempts": 0,
             "locked_until": ""}
    if codes is None:
        codes = [{"id": "C1", "code": "123456", "email": SAM,
                  "expires": EXPIRES, "used": False}]
    confirm = new if confirm is None else confirm
    with mock.patch("jobfinder.accounts.save_record", return_value=saves):
        message = accounts.complete_password_reset(
            email, code, new, confirm, [sam, priya], codes, now)
    return message, sam, codes


class TestResetCategoryPartition(unittest.TestCase):

    # Frames 1 to 3: code format [error] choices
    def test_frame_01_code_too_short(self):
        self.assertEqual(run(code="12345")[0],
                         "Error: a reset code is 6 digits")

    def test_frame_02_code_too_long(self):
        self.assertEqual(run(code="1234567")[0],
                         "Error: a reset code is 6 digits")

    def test_frame_03_code_has_a_letter(self):
        self.assertEqual(run(code="12345a")[0],
                         "Error: a reset code is 6 digits")

    # Frame 4: mailbox [single], then frame 5 [error]
    def test_frame_04_code_in_twice_newest_is_right(self):
        codes = [{"id": "C1", "code": "123456",
                  "email": "priya@example.com", "expires": EXPIRES,
                  "used": False},
                 {"id": "C2", "code": "123456", "email": SAM,
                  "expires": EXPIRES, "used": False}]
        message, _, codes = run(codes=codes)
        self.assertEqual(message, DONE)
        self.assertTrue(codes[1]["used"])

    def test_frame_05_code_not_in_the_mailbox(self):
        self.assertEqual(run(code="654321")[0],
                         "Error: that reset code is not recognised")

    # Frames 6 to 8: email
    def test_frame_06_same_account_other_letter_case(self):
        self.assertEqual(run(email=" SAM@Example.COM ")[0], DONE)

    def test_frame_07_a_different_account(self):
        self.assertEqual(
            run(email="priya@example.com")[0],
            "Error: that reset code was sent to a different account")

    def test_frame_08_unknown_email(self):
        self.assertEqual(
            run(email="nobody@example.com")[0],
            "Error: that reset code was sent to a different account")

    # Frame 9: code use
    def test_frame_09_code_already_used(self):
        codes = [{"id": "C1", "code": "123456", "email": SAM,
                  "expires": EXPIRES, "used": True}]
        self.assertEqual(run(codes=codes)[0],
                         "Error: that reset code has already been used")

    # Frames 10, 11: time
    def test_frame_10_exactly_at_expiry(self):
        self.assertEqual(run(now=EXPIRES)[0], DONE)

    def test_frame_11_after_expiry(self):
        self.assertEqual(
            run(now="2026-12-14 09:31")[0],
            "Error: that reset code has expired, ask for a new one")

    # Frames 12 to 14: new password
    def test_frame_12_new_password_too_short(self):
        self.assertEqual(run(new="Ab1")[0], WEAK)

    def test_frame_13_new_password_missing_a_type(self):
        self.assertEqual(run(new="maple2026")[0], WEAK)

    def test_frame_14_new_password_same_as_old(self):
        self.assertEqual(
            run(new="Leicester1")[0],
            "Error: the new password is the same as the old one")

    # Frame 15: confirmation
    def test_frame_15_confirmation_differs(self):
        self.assertEqual(run(confirm="Maple2027")[0],
                         "Error: the two passwords do not match")

    # Frame 16: saving
    def test_frame_16_saving_fails(self):
        message, sam, codes = run(saves=False)
        self.assertEqual(message,
                         "Error: the new password could not be saved")
        self.assertEqual(sam["password"], "Leicester1")
        self.assertFalse(codes[0]["used"])

    # Frames 17, 18: the combined valid frames
    def test_frame_17_valid_account_not_locked(self):
        message, sam, codes = run()
        self.assertEqual(message, DONE)
        self.assertEqual(sam["password"], "Maple2026")
        self.assertTrue(codes[0]["used"])

    def test_frame_18_valid_account_locked(self):
        message, sam, _ = run(failed_attempts=3,
                              locked_until="2026-12-14 09:15")
        self.assertEqual(message, DONE)
        self.assertEqual(sam["failed_attempts"], 0)
        self.assertEqual(sam["locked_until"], "")


if __name__ == "__main__":
    unittest.main()
