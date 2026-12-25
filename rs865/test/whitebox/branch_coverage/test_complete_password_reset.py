"""WHITE-BOX TESTING: BRANCH COVERAGE for US03 complete_password_reset.

Technique: branch coverage (white-box).
Adequacy criterion: every branch in the control flow graph must be run
at least once. Each `if` has two branches: True (the condition holds)
and False (the function carries on). 9 decisions give 18 branches.

How the tests below cover them (decision numbers match the comments in
jobfinder/accounts.py):

    test_branch_all_decisions_false   False of 1 to 9 (the whole
                                     success path)
    test_branch_1_true ... 9_true    True of decisions 1 to 9, one test
                                     each (every error message)

That is 10 tests for the 18 branches. Run with branch measurement on:
    python -m coverage run --branch -m unittest discover \
        -s rs865/test/whitebox/branch_coverage -t .
    python -m coverage report -m
"""
import unittest
from unittest import mock

from jobfinder import accounts

NOW = "2026-12-14 09:00"


class TestResetBranchCoverage(unittest.TestCase):

    def reset(self, email="sam@example.com", code="123456",
              new="Maple2026", confirm=None, now=NOW, saves=True,
              record=None, account=None):
        self.account = {"id": "U1", "name": "Sam",
                        "email": "sam@example.com",
                        "password": "Leicester1", "failed_attempts": 0,
                        "locked_until": ""}
        self.account.update(account or {})
        self.record = {"id": "C1", "code": "123456",
                       "email": "sam@example.com",
                       "expires": "2026-12-14 09:30", "used": False}
        self.record.update(record or {})
        if confirm is None:
            confirm = new
        with mock.patch("jobfinder.accounts.save_record",
                        return_value=saves):
            return accounts.complete_password_reset(
                email, code, new, confirm, [self.account],
                [self.record], now)

    def test_branch_all_decisions_false(self):
        self.assertEqual(self.reset(),
                         "Password changed. You can now sign in")
        self.assertEqual(self.account["password"], "Maple2026")
        self.assertTrue(self.record["used"])

    def test_branch_1_true(self):
        self.assertEqual(self.reset(code="12345"),
                         "Error: a reset code is 6 digits")

    def test_branch_2_true(self):
        self.assertEqual(self.reset(code="999999"),
                         "Error: that reset code is not recognised")

    def test_branch_3_true(self):
        self.assertEqual(
            self.reset(email="nobody@example.com"),
            "Error: that reset code was sent to a different account")

    def test_branch_4_true(self):
        self.assertEqual(self.reset(record={"used": True}),
                         "Error: that reset code has already been used")

    def test_branch_5_true(self):
        self.assertEqual(
            self.reset(now="2026-12-14 09:31"),
            "Error: that reset code has expired, ask for a new one")

    def test_branch_6_true(self):
        self.assertEqual(
            self.reset(new="maple2026"),
            "Error: the password needs 8 characters with a capital, a "
            "small letter and a number")

    def test_branch_7_true(self):
        self.assertEqual(
            self.reset(new="Leicester1"),
            "Error: the new password is the same as the old one")

    def test_branch_8_true(self):
        self.assertEqual(self.reset(confirm="Maple2027"),
                         "Error: the two passwords do not match")

    def test_branch_9_true(self):
        self.assertEqual(self.reset(saves=False),
                         "Error: the new password could not be saved")
        self.assertEqual(self.account["password"], "Leicester1")
        self.assertFalse(self.record["used"])


if __name__ == "__main__":
    unittest.main()