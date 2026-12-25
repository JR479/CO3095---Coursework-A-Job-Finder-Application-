"""BLACK-BOX TEST: CATEGORY PARTITION for US02 sign_in.
Technique: category partition. The categories, choices and constraints
are in sign_in_spec.txt. TSLgenerator turned them into 17 test frames
(sign_in_frames.tsl). Each test below is one frame, named by its Test
Case number. Constraints used: [error], [single], [property], [if]."""
import unittest

from jobfinder import accounts

NOW = "2026-12-14 09:00"
LOCKED_NOW = "2026-12-14 09:10"      # still inside a lock until 09:15
OVER = "2026-12-14 08:30"            # a lock that has already ended
WRONG = "Error: wrong password"
LOCK_MSG = "Error: wrong password. The account is locked for 15 minutes"
OK = "Signed in as Sam"


def run(earlier=0, password="Leicester1", nobody=True, locked_until="",
        email="sam@example.com", other="", **account_changes):
    """Build the account and session a frame describes, then sign in."""
    account = {"id": "U1", "name": "Sam", "email": "sam@example.com",
               "password": "Leicester1", "role": "seeker",
               "verified": True, "disabled": False,
               "failed_attempts": earlier, "locked_until": locked_until}
    account.update(account_changes)
    signed_in = other or ("" if nobody else "sam@example.com")
    session = {"email": signed_in, "role": "", "pending": {}}
    now = LOCKED_NOW if locked_until > NOW else NOW
    message = accounts.sign_in(email, password, [account], session, now)
    return message, account, session


class TestSignInCategoryPartition(unittest.TestCase):

    # Frames 1 to 4: [error] choices, one frame each
    def test_frame_01_unknown_email(self):
        self.assertEqual(run(email="nobody@example.com")[0],
                         "Error: there is no account with that email")

    def test_frame_02_disabled_account(self):
        self.assertEqual(run(disabled=True)[0],
                         "Error: this account has been disabled")

    def test_frame_04_locked_time_not_over(self):
        message, _, session = run(earlier=3, locked_until="2026-12-14 09:15")
        self.assertEqual(
            message, "Error: too many wrong passwords, try again after "
                     "2026-12-14 09:15")
        self.assertEqual(session["email"], "")

    # Frames 3, 5: [single] choices
    def test_frame_03_not_verified(self):
        self.assertEqual(
            run(verified=False)[0],
            "Error: this email address has not been verified yet")

    def test_frame_05_another_user_signed_in(self):
        message, _, _ = run(other="priya@example.com")
        self.assertEqual(
            message, "Error: priya@example.com is signed in on this "
                     "computer and must sign out first")

    # Frames 6 to 14: not locked, 0 / 1 / 2 earlier wrong passwords
    def test_frame_06_no_earlier_wrong_correct_nobody(self):
        message, account, session = run(0)
        self.assertEqual(message, OK)
        self.assertEqual(session["email"], "sam@example.com")

    def test_frame_07_no_earlier_wrong_correct_same_user(self):
        self.assertEqual(run(0, nobody=False)[0], OK)

    def test_frame_08_no_earlier_wrong_wrong_password(self):
        message, account, _ = run(0, password="wrong")
        self.assertEqual(message, WRONG)
        self.assertEqual(account["failed_attempts"], 1)

    def test_frame_09_one_earlier_wrong_correct_nobody(self):
        message, account, _ = run(1)
        self.assertEqual(message, OK)
        self.assertEqual(account["failed_attempts"], 0)

    def test_frame_10_one_earlier_wrong_correct_same_user(self):
        self.assertEqual(run(1, nobody=False)[0], OK)

    def test_frame_11_one_earlier_wrong_wrong_password(self):
        message, account, _ = run(1, password="wrong")
        self.assertEqual(message, WRONG)
        self.assertEqual(account["failed_attempts"], 2)
        self.assertEqual(account["locked_until"], "")

    def test_frame_12_two_earlier_wrong_correct_nobody(self):
        message, account, _ = run(2)
        self.assertEqual(message, OK)
        self.assertEqual(account["failed_attempts"], 0)

    def test_frame_13_two_earlier_wrong_correct_same_user(self):
        self.assertEqual(run(2, nobody=False)[0], OK)

    def test_frame_14_two_earlier_wrong_wrong_password_locks(self):
        message, account, _ = run(2, password="wrong")
        self.assertEqual(message, LOCK_MSG)
        self.assertEqual(account["locked_until"], "2026-12-14 09:15")

    # Frames 15 to 17: lock time over (earlier count is cleared)
    def test_frame_15_lock_over_correct_nobody(self):
        message, account, _ = run(3, locked_until=OVER)
        self.assertEqual(message, OK)
        self.assertEqual(account["locked_until"], "")
        self.assertEqual(account["failed_attempts"], 0)

    def test_frame_16_lock_over_correct_same_user(self):
        self.assertEqual(run(3, nobody=False, locked_until=OVER)[0], OK)

    def test_frame_17_lock_over_wrong_password_counts_from_one(self):
        message, account, _ = run(3, password="wrong", locked_until=OVER)
        self.assertEqual(message, WRONG)
        self.assertEqual(account["failed_attempts"], 1)
        self.assertEqual(account["locked_until"], "")


if __name__ == "__main__":
    unittest.main()
