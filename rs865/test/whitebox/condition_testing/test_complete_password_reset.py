"""WHITE-BOX TESTING: CONDITION TESTING for US03 complete_password_reset.

Technique: condition testing (white-box).
A condition is a logical expression that is True or False. Every
condition must be made True at least once and False at least once. When
a decision joins conditions with `or`, each part is tested on its own.
Tests are designed from the code, so the table lists the conditions in
complete_password_reset and in the helpers it calls.
"""
import unittest
from unittest import mock

from jobfinder import accounts

NOW = "2026-12-14 09:00"


class TestResetConditions(unittest.TestCase):

    def reset(self, email="sam@example.com", code="123456",
              new="Maple2026", confirm=None, now=NOW, saves=True,
              records=None, record_email="sam@example.com",
              **record_changes):
        self.account = {"id": "U1", "name": "Sam",
                        "email": "sam@example.com",
                        "password": "Leicester1", "failed_attempts": 0,
                        "locked_until": ""}
        record = {"id": "C1", "code": "123456",
                  "email": record_email,
                  "expires": "2026-12-14 09:30", "used": False}
        record.update(record_changes)
        self.records = [record] if records is None else records
        if confirm is None:
            confirm = new
        with mock.patch("jobfinder.accounts.save_record",
                        return_value=saves):
            return accounts.complete_password_reset(
                email, code, new, confirm, [self.account],
                self.records, now)

    # Decision 1: C1a and C1b
    def test_c1a_true_wrong_length(self):
        self.assertEqual(self.reset(code="12345"),
                         "Error: a reset code is 6 digits")

    def test_c1a_false_c1b_true_not_digits(self):
        self.assertEqual(self.reset(code="12345a"),
                         "Error: a reset code is 6 digits")

    def test_c1a_false_c1b_false_goes_on(self):
        self.assertEqual(self.reset(),
                         "Password changed. You can now sign in")

    # C2
    def test_c2_true_code_not_in_mailbox(self):
        self.assertEqual(self.reset(code="999999"),
                         "Error: that reset code is not recognised")

    def test_c2_false_code_found(self):
        self.assertNotEqual(self.reset(),
                            "Error: that reset code is not recognised")

    # Decision 3: C3a and C3b
    def test_c3a_true_no_account(self):
        self.assertEqual(
            self.reset(email="nobody@example.com"),
            "Error: that reset code was sent to a different account")

    def test_c3a_false_c3b_true_other_account(self):
        self.assertEqual(
            self.reset(record_email="priya@example.com"),
            "Error: that reset code was sent to a different account")

    def test_c3a_false_c3b_false_goes_on(self):
        self.assertNotEqual(
            self.reset(),
            "Error: that reset code was sent to a different account")

    # C4
    def test_c4_true_used(self):
        self.assertEqual(self.reset(used=True),
                         "Error: that reset code has already been used")

    def test_c4_false_unused(self):
        self.assertNotEqual(self.reset(),
                            "Error: that reset code has already been used")

    # C5
    def test_c5_true_after_expiry(self):
        self.assertEqual(
            self.reset(now="2026-12-14 09:31"),
            "Error: that reset code has expired, ask for a new one")

    def test_c5_false_before_expiry(self):
        self.assertEqual(self.reset(now="2026-12-14 09:29"),
                         "Password changed. You can now sign in")

    def test_c5_false_at_expiry(self):
        self.assertEqual(self.reset(now="2026-12-14 09:30"),
                         "Password changed. You can now sign in")

    # C6
    def test_c6_true_weak_password(self):
        self.assertTrue(self.reset(new="maple2026").startswith(
            "Error: the password needs"))

    def test_c6_false_strong_password(self):
        self.assertFalse(self.reset().startswith(
            "Error: the password needs"))

    # C7
    def test_c7_true_same_as_old(self):
        self.assertEqual(
            self.reset(new="Leicester1"),
            "Error: the new password is the same as the old one")

    def test_c7_false_different(self):
        self.assertNotEqual(
            self.reset(),
            "Error: the new password is the same as the old one")

    # C8
    def test_c8_true_confirmation_differs(self):
        self.assertEqual(self.reset(confirm="Maple2027"),
                         "Error: the two passwords do not match")

    def test_c8_false_confirmation_matches(self):
        self.assertNotEqual(self.reset(),
                            "Error: the two passwords do not match")

    # C9
    def test_c9_true_save_fails(self):
        self.assertEqual(self.reset(saves=False),
                         "Error: the new password could not be saved")

    def test_c9_false_save_works(self):
        self.assertEqual(self.reset(saves=True),
                         "Password changed. You can now sign in")

    # Helper _find_code: H1 and H2
    def test_h2_empty_mailbox(self):
        self.assertEqual(self.reset(records=[]),
                         "Error: that reset code is not recognised")

    def test_h1_false_then_true_second_record_matches(self):
        other = {"id": "C0", "code": "654321",
                 "email": "sam@example.com",
                 "expires": "2026-12-14 09:30", "used": False}
        mine = {"id": "C1", "code": "123456",
                "email": "sam@example.com",
                "expires": "2026-12-14 09:30", "used": False}
        self.assertEqual(self.reset(records=[other, mine]),
                         "Password changed. You can now sign in")
        self.assertTrue(mine["used"])
        self.assertFalse(other["used"])

    def test_h1_true_twice_newest_record_is_used(self):
        old = {"id": "C0", "code": "123456", "email": "sam@example.com",
               "expires": "2026-12-14 09:30", "used": False}
        new = {"id": "C1", "code": "123456", "email": "sam@example.com",
               "expires": "2026-12-14 09:30", "used": False}
        self.assertEqual(self.reset(records=[old, new]),
                         "Password changed. You can now sign in")
        self.assertTrue(new["used"])
        self.assertFalse(old["used"])


if __name__ == "__main__":
    unittest.main()