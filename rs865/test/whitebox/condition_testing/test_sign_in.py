"""WHITE-BOX TESTING: CONDITION TESTING for US02 sign_in.

Technique: condition testing (white-box).
A condition is a logical expression that is True or False. Every
condition must be made True at least once and False at least once. When
a decision joins conditions with `and`, each part is tested on its own.
Tests are designed from the code, so the table lists the conditions in
sign_in and in the helper it calls.

"""
import unittest

from jobfinder import accounts, find_account

NOW = "2026-12-14 09:00"


class TestSignInConditions(unittest.TestCase):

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

    # A1
    def test_a1_true_no_account(self):
        self.assertEqual(self.sign_in(email="nobody@example.com"),
                         "Error: there is no account with that email")

    def test_a1_false_account_found(self):
        self.assertEqual(self.sign_in(), "Signed in as Sam")

    # A2
    def test_a2_true_disabled(self):
        self.assertEqual(self.sign_in(disabled=True),
                         "Error: this account has been disabled")

    def test_a2_false_enabled(self):
        self.assertEqual(self.sign_in(disabled=False), "Signed in as Sam")

    # A3a and A3b
    def test_a3a_false_no_lock_set(self):
        self.assertEqual(self.sign_in(locked_until=""), "Signed in as Sam")

    def test_a3a_true_a3b_true_still_locked(self):
        self.assertEqual(
            self.sign_in(failed_attempts=3, locked_until="2026-12-14 09:01"),
            "Error: too many wrong passwords, try again after "
            "2026-12-14 09:01")

    def test_a3a_true_a3b_false_lock_ended(self):
        self.assertEqual(
            self.sign_in(failed_attempts=3, locked_until="2026-12-14 08:59"),
            "Signed in as Sam")

    def test_a3b_false_lock_ends_exactly_now(self):
        self.assertEqual(
            self.sign_in(failed_attempts=3, locked_until=NOW),
            "Signed in as Sam")

    # A4
    def test_a4_true_lock_ended_is_cleared(self):
        self.sign_in(failed_attempts=3, locked_until="2026-12-14 08:00")
        self.assertEqual(self.account["locked_until"], "")
        self.assertEqual(self.account["failed_attempts"], 0)

    def test_a4_false_no_lock_so_count_kept_on_wrong_password(self):
        self.sign_in(password="wrong", failed_attempts=1)
        self.assertEqual(self.account["failed_attempts"], 2)

    # A5
    def test_a5_true_wrong_password(self):
        self.assertEqual(self.sign_in(password="wrong"),
                         "Error: wrong password")

    def test_a5_false_right_password(self):
        self.assertEqual(self.sign_in(password="Leicester1"),
                         "Signed in as Sam")

    # A6
    def test_a6_true_third_wrong_password(self):
        self.assertEqual(
            self.sign_in(password="wrong", failed_attempts=2),
            "Error: wrong password. The account is locked for 15 minutes")

    def test_a6_false_second_wrong_password(self):
        self.assertEqual(
            self.sign_in(password="wrong", failed_attempts=1),
            "Error: wrong password")
        self.assertEqual(self.account["locked_until"], "")

    # A7
    def test_a7_true_not_verified(self):
        self.assertEqual(
            self.sign_in(verified=False),
            "Error: this email address has not been verified yet")

    def test_a7_false_verified(self):
        self.assertEqual(self.sign_in(verified=True), "Signed in as Sam")

    # A8
    def test_a8_true_earlier_failures_cleared(self):
        self.sign_in(failed_attempts=2)
        self.assertEqual(self.account["failed_attempts"], 0)

    def test_a8_false_no_earlier_failures(self):
        self.sign_in(failed_attempts=0)
        self.assertEqual(self.account["failed_attempts"], 0)

    # A9
    def test_a9_false_nobody_signed_in(self):
        self.assertEqual(self.sign_in(signed_in=""), "Signed in as Sam")

    def test_a9_false_same_email_signed_in(self):
        self.assertEqual(self.sign_in(signed_in="sam@example.com"),
                         "Signed in as Sam")

    def test_a9_true_other_email_signed_in(self):
        self.assertEqual(
            self.sign_in(signed_in="priya@example.com"),
            "Error: priya@example.com is signed in on this computer and "
            "must sign out first")

    # D1 in find_account
    def test_d1_true_and_false_across_two_accounts(self):
        people = [{"email": "a@x.com", "id": "U1"},
                  {"email": "b@x.com", "id": "U2"}]
        self.assertEqual(find_account(people, " B@X.com ")["id"], "U2")
        self.assertIsNone(find_account(people, "c@x.com"))


if __name__ == "__main__":
    unittest.main()