"""WHITE-BOX TEST: STATEMENT COVERAGE for US03 complete_password_reset.
Technique: statement coverage. Every statement must run at least once.
Each `return` line sits behind its own `if`, so each needs its own test."""
import unittest
from unittest import mock

from jobfinder import accounts

NOW = "2026-12-14 09:00"


class TestResetStatementCoverage(unittest.TestCase):

    def reset(self, email="sam@example.com", code="123456",
              new="Maple2026", confirm=None, now=NOW, saves=True,
              **record_changes):
        self.account = {"id": "U1", "name": "Sam",
                        "email": "sam@example.com",
                        "password": "Leicester1", "failed_attempts": 2,
                        "locked_until": "2026-12-14 09:15"}
        self.record = {"id": "C1", "code": "123456",
                       "email": "sam@example.com",
                       "expires": "2026-12-14 09:30", "used": False}
        self.record.update(record_changes)
        if confirm is None:
            confirm = new
        with mock.patch("jobfinder.accounts.save_record",
                        return_value=saves):
            return accounts.complete_password_reset(
                email, code, new, confirm, [self.account],
                [self.record], now)

    # The statements that run on success: find the record and account,
    # backup, set the password, clear the lock, mark the code used.
    def test_stmt_success_path(self):
        self.assertEqual(self.reset(),
                         "Password changed. You can now sign in")
        self.assertEqual(self.account["password"], "Maple2026")
        self.assertEqual(self.account["failed_attempts"], 0)
        self.assertEqual(self.account["locked_until"], "")
        self.assertTrue(self.record["used"])

    # Return in decision 1.
    def test_stmt_bad_code_format(self):
        self.assertEqual(self.reset(code="12ab56"),
                         "Error: a reset code is 6 digits")

    # Return in decision 2.
    def test_stmt_code_not_recognised(self):
        self.assertEqual(self.reset(code="999999"),
                         "Error: that reset code is not recognised")

    # Return in decision 3.
    def test_stmt_different_account(self):
        self.assertEqual(
            self.reset(email="nobody@example.com"),
            "Error: that reset code was sent to a different account")

    # Return in decision 4.
    def test_stmt_already_used(self):
        self.assertEqual(self.reset(used=True),
                         "Error: that reset code has already been used")

    # Return in decision 5.
    def test_stmt_expired(self):
        self.assertEqual(
            self.reset(now="2026-12-14 09:31"),
            "Error: that reset code has expired, ask for a new one")

    # Return in decision 6 (the message is built over three lines).
    def test_stmt_weak_password(self):
        self.assertEqual(
            self.reset(new="short1A"),
            "Error: the password needs 8 characters with a capital, a "
            "small letter and a number")

    # Return in decision 7.
    def test_stmt_same_as_old(self):
        self.assertEqual(
            self.reset(new="Leicester1"),
            "Error: the new password is the same as the old one")

    # Return in decision 8.
    def test_stmt_confirmation_differs(self):
        self.assertEqual(self.reset(confirm="Maple2027"),
                         "Error: the two passwords do not match")

    # The restore call and the return in decision 9.
    def test_stmt_save_fails_and_restores(self):
        self.assertEqual(self.reset(saves=False),
                         "Error: the new password could not be saved")
        self.assertEqual(self.account["password"], "Leicester1")
        self.assertEqual(self.account["failed_attempts"], 2)
        self.assertEqual(self.account["locked_until"], "2026-12-14 09:15")
        self.assertFalse(self.record["used"])

    # Statements in the helpers the function uses.
    def test_stmt_issue_reset_code_and_unknown_email(self):
        accts = [{"id": "U1", "name": "Sam", "email": "sam@example.com",
                  "password": "Leicester1", "failed_attempts": 0,
                  "locked_until": ""}]
        box = []
        self.assertEqual(
            accounts.issue_reset_code("nobody@example.com", accts, box,
                                      NOW), "")
        self.assertEqual(box, [])
        code = accounts.issue_reset_code("sam@example.com", accts, box,
                                         NOW)
        self.assertEqual(len(code), 6)
        self.assertEqual(box[0]["expires"], "2026-12-14 09:30")
        self.assertFalse(box[0]["used"])


if __name__ == "__main__":
    unittest.main()