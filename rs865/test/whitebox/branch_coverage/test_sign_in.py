"""WHITE-BOX TESTING: BRANCH COVERAGE for US02 sign_in.

Technique: branch coverage (white-box).
Adequacy criterion: every branch in the control flow graph must be run
at least once. Each `if` has two branches: True (the condition holds)
and False (the function carries on). 9 decisions give 18 branches.

How the tests below cover them (decision numbers match the comments in
jobfinder/accounts.py):

    test_branch_all_decisions_false   False of 1 to 5, 7, 8 and 9 (the
                                     whole success path)
    test_branch_1_true ... 4_true    True of 1 to 4
    test_branch_5_true               True of 5, False of 6 (first wrong
                                     password, no lock)
    test_branch_6_true               True of 6 (third wrong password)
    test_branch_7_true               True of 7 (not verified)
    test_branch_8_true               True of 8 (earlier failures cleared)
    test_branch_9_true               True of 9 (someone else signed in)

That is 10 tests for the 18 branches. Run with branch measurement on:
    python -m coverage run --branch -m unittest discover \
        -s rs865/test/whitebox/branch_coverage -t .
    python -m coverage report -m
"""
import unittest

from jobfinder import accounts

NOW = "2026-12-14 09:00"


class TestSignInBranchCoverage(unittest.TestCase):

    def sign_in(self, email="sam@example.com", password="Leicester1",
                signed_in="", now=NOW, **changes):
        self.account = {"id": "U1", "name": "Sam",
                        "email": "sam@example.com",
                        "password": "Leicester1", "role": "seeker",
                        "verified": True, "disabled": False,
                        "failed_attempts": 0, "locked_until": ""}
        self.account.update(changes)
        self.session = {"email": signed_in, "role": "", "pending": {}}
        return accounts.sign_in(email, password, [self.account],
                                self.session, now)

    def test_branch_all_decisions_false(self):
        self.assertEqual(self.sign_in(), "Signed in as Sam")
        self.assertEqual(self.session["email"], "sam@example.com")

    def test_branch_1_true(self):
        self.assertEqual(self.sign_in(email="nobody@example.com"),
                         "Error: there is no account with that email")

    def test_branch_2_true(self):
        self.assertEqual(self.sign_in(disabled=True),
                         "Error: this account has been disabled")

    def test_branch_3_true(self):
        self.assertEqual(
            self.sign_in(failed_attempts=3, locked_until="2026-12-14 09:15"),
            "Error: too many wrong passwords, try again after "
            "2026-12-14 09:15")

    def test_branch_4_true(self):
        self.assertEqual(
            self.sign_in(failed_attempts=3, locked_until="2026-12-14 08:30"),
            "Signed in as Sam")
        self.assertEqual(self.account["locked_until"], "")

    def test_branch_5_true(self):
        self.assertEqual(self.sign_in(password="wrong"),
                         "Error: wrong password")
        self.assertEqual(self.account["failed_attempts"], 1)

    def test_branch_6_true(self):
        self.assertEqual(
            self.sign_in(password="wrong", failed_attempts=2),
            "Error: wrong password. The account is locked for 15 minutes")
        self.assertEqual(self.account["locked_until"], "2026-12-14 09:15")

    def test_branch_7_true(self):
        self.assertEqual(
            self.sign_in(verified=False),
            "Error: this email address has not been verified yet")

    def test_branch_8_true(self):
        self.assertEqual(self.sign_in(failed_attempts=1), "Signed in as Sam")
        self.assertEqual(self.account["failed_attempts"], 0)

    def test_branch_9_true(self):
        self.assertEqual(
            self.sign_in(signed_in="priya@example.com"),
            "Error: priya@example.com is signed in on this computer and "
            "must sign out first")


if __name__ == "__main__":
    unittest.main()