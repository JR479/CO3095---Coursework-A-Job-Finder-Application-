"""BLACK-BOX TEST: EQUIVALENCE PARTITIONING for US02 sign_in.
Technique: equivalence partitioning. Inputs are split into
classes that the function treats the same. One test per class, and only
one input is invalid at a time. V = valid class, I = invalid class."""
import unittest

from jobfinder import accounts

NOW = "2026-12-14 09:00"


def make_account(**changes):
    account = {"id": "U1", "name": "Sam", "email": "sam@example.com",
               "password": "Leicester1", "role": "seeker",
               "verified": True, "disabled": False,
               "failed_attempts": 0, "locked_until": ""}
    account.update(changes)
    return account


def sign_in(account=None, email="sam@example.com", password="Leicester1",
            session=None, now=NOW):
    """Call sign_in with one account and return the message and state."""
    account = make_account() if account is None else account
    session = {"email": "", "role": "", "pending": {}} \
        if session is None else session
    message = accounts.sign_in(email, password, [account], session, now)
    return message, account, session


class TestSignInEquivalencePartitioning(unittest.TestCase):

    #  valid classes

    def test_v1_correct_details_signs_in(self):
        message, _, session = sign_in()
        self.assertEqual(message, "Signed in as Sam")
        self.assertEqual(session["email"], "sam@example.com")
        self.assertEqual(session["role"], "seeker")

    def test_v2_email_in_other_letter_case_and_spaces(self):
        message, _, _ = sign_in(email="  SAM@Example.COM ")
        self.assertEqual(message, "Signed in as Sam")

    def test_v3_same_user_already_signed_in(self):
        session = {"email": "sam@example.com", "role": "seeker",
                   "pending": {}}
        message, _, _ = sign_in(session=session)
        self.assertEqual(message, "Signed in as Sam")

    def test_v4_earlier_wrong_passwords_are_cleared(self):
        message, account, _ = sign_in(make_account(failed_attempts=2))
        self.assertEqual(message, "Signed in as Sam")
        self.assertEqual(account["failed_attempts"], 0)

    def test_v5_lockout_over_signs_in_and_clears_lock(self):
        account = make_account(failed_attempts=3,
                               locked_until="2026-12-14 08:30")
        message, account, _ = sign_in(account)
        self.assertEqual(message, "Signed in as Sam")
        self.assertEqual(account["locked_until"], "")
        self.assertEqual(account["failed_attempts"], 0)

    #  invalid classes

    def test_i1_no_account_with_that_email(self):
        message, _, session = sign_in(email="nobody@example.com")
        self.assertEqual(message,
                         "Error: there is no account with that email")
        self.assertEqual(session["email"], "")

    def test_i2_account_disabled(self):
        message, _, _ = sign_in(make_account(disabled=True))
        self.assertEqual(message, "Error: this account has been disabled")

    def test_i3_account_locked(self):
        account = make_account(failed_attempts=3,
                               locked_until="2026-12-14 09:10")
        message, _, session = sign_in(account)
        self.assertEqual(
            message, "Error: too many wrong passwords, try again after "
                     "2026-12-14 09:10")
        self.assertEqual(session["email"], "")

    def test_i4_first_wrong_password(self):
        message, account, session = sign_in(password="wrong")
        self.assertEqual(message, "Error: wrong password")
        self.assertEqual(account["failed_attempts"], 1)
        self.assertEqual(session["email"], "")

    def test_i5_second_wrong_password(self):
        message, account, _ = sign_in(make_account(failed_attempts=1),
                                      password="wrong")
        self.assertEqual(message, "Error: wrong password")
        self.assertEqual(account["failed_attempts"], 2)

    def test_i6_third_wrong_password_locks_account(self):
        message, account, _ = sign_in(make_account(failed_attempts=2),
                                      password="wrong")
        self.assertEqual(
            message, "Error: wrong password. The account is locked for "
                     "15 minutes")
        self.assertEqual(account["failed_attempts"], 3)
        self.assertEqual(account["locked_until"], "2026-12-14 09:15")

    def test_i7_wrong_password_after_lockout_over_starts_count_again(self):
        account = make_account(failed_attempts=3,
                               locked_until="2026-12-14 08:30")
        message, account, _ = sign_in(account, password="wrong")
        self.assertEqual(message, "Error: wrong password")
        self.assertEqual(account["failed_attempts"], 1)
        self.assertEqual(account["locked_until"], "")

    def test_i8_email_not_verified(self):
        message, _, session = sign_in(make_account(verified=False))
        self.assertEqual(
            message, "Error: this email address has not been verified yet")
        self.assertEqual(session["email"], "")

    def test_i9_someone_else_signed_in(self):
        session = {"email": "priya@example.com", "role": "seeker",
                   "pending": {}}
        message, _, session = sign_in(session=session)
        self.assertEqual(
            message, "Error: priya@example.com is signed in on this "
                     "computer and must sign out first")
        self.assertEqual(session["email"], "priya@example.com")

    # which message wins when two things are wrong

    def test_i10_disabled_and_locked_says_disabled(self):
        account = make_account(disabled=True, failed_attempts=3,
                               locked_until="2026-12-14 09:10")
        self.assertEqual(sign_in(account)[0],
                         "Error: this account has been disabled")

    def test_i11_locked_and_wrong_password_says_locked(self):
        account = make_account(failed_attempts=3,
                               locked_until="2026-12-14 09:10")
        self.assertTrue(sign_in(account, password="wrong")[0]
                        .startswith("Error: too many wrong passwords"))

    def test_i12_not_verified_and_wrong_password_says_wrong(self):
        self.assertEqual(
            sign_in(make_account(verified=False), password="wrong")[0],
            "Error: wrong password")


if __name__ == "__main__":
    unittest.main()