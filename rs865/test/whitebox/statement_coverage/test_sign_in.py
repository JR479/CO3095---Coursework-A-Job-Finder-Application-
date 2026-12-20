"""WHITE-BOX TEST: STATEMENT COVERAGE for US02 sign_in.
Technique: statement coverage. Every statement must run at least once.
Each `return` line sits behind its own `if`, so each needs its own test."""
import unittest

from jobfinder import accounts

NOW = "2026-12-14 09:00"


class TestSignInStatementCoverage(unittest.TestCase):

    def sign_in(self, email="sam@example.com", password="Leicester1",
                signed_in="", **changes):
        self.account = {"id": "U1", "name": "Sam",
                        "email": "sam@example.com",
                        "password": "Leicester1", "role": "seeker",
                        "verified": True, "disabled": False,
                        "failed_attempts": 0, "locked_until": ""}
        self.account.update(changes)
        self.session = {"email": signed_in, "role": "", "pending": {}}
        return accounts.sign_in(email, password, [self.account],
                                self.session, NOW)

    # Return in decision 1.
    def test_stmt_no_account(self):
        self.assertEqual(self.sign_in(email="nobody@example.com"),
                         "Error: there is no account with that email")

    # Return in decision 2.
    def test_stmt_disabled(self):
        self.assertEqual(self.sign_in(disabled=True),
                         "Error: this account has been disabled")

    # Return in decision 3.
    def test_stmt_locked(self):
        self.assertEqual(
            self.sign_in(failed_attempts=3, locked_until="2026-12-14 09:15"),
            "Error: too many wrong passwords, try again after "
            "2026-12-14 09:15")

    # Return "wrong password" (decision 5 only).
    def test_stmt_wrong_password_below_limit(self):
        self.assertEqual(self.sign_in(password="wrong"),
                         "Error: wrong password")

    # The lock line and the "locked for 15 minutes" return (decision 6).
    def test_stmt_wrong_password_locks_account(self):
        self.assertEqual(
            self.sign_in(password="wrong", failed_attempts=2),
            "Error: wrong password. The account is locked for 15 minutes")

    # Return in decision 7.
    def test_stmt_not_verified(self):
        self.assertEqual(
            self.sign_in(verified=False),
            "Error: this email address has not been verified yet")

    # Return in decision 9.
    def test_stmt_other_user_signed_in(self):
        self.assertEqual(
            self.sign_in(signed_in="priya@example.com"),
            "Error: priya@example.com is signed in on this computer and "
            "must sign out first")

    # The two lines that clear an ended lock (decision 4), then the
    # lines that sign the user in.
    def test_stmt_lock_ended_then_signed_in(self):
        self.assertEqual(
            self.sign_in(failed_attempts=3, locked_until="2026-12-14 08:00"),
            "Signed in as Sam")
        self.assertEqual(self.session["email"], "sam@example.com")
        self.assertEqual(self.session["role"], "seeker")

    # The line that clears earlier wrong passwords (decision 8).
    def test_stmt_earlier_failures_cleared(self):
        self.assertEqual(self.sign_in(failed_attempts=2), "Signed in as Sam")
        self.assertEqual(self.account["failed_attempts"], 0)


if __name__ == "__main__":
    unittest.main()