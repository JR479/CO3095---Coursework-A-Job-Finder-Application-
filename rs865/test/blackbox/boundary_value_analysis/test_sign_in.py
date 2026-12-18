"""BLACK-BOX TEST: BOUNDARY VALUE ANALYSIS for US02 sign_in.
Technique: boundary value analysis. Tests sit just below, on
and just above each edge: the lockout end time, the 3 wrong password
limit, the 15 minute lock across the end of an hour, day, month and
year, empty and one-off text, and the signed in email. B = boundary."""
import unittest

from jobfinder import accounts

NOW = "2026-12-14 09:00"
LOCKED = "Error: too many wrong passwords, try again after "
LOCK_MSG = "Error: wrong password. The account is locked for 15 minutes"


def make_account(**changes):
    account = {"id": "U1", "name": "Sam", "email": "sam@example.com",
               "password": "Leicester1", "role": "seeker",
               "verified": True, "disabled": False,
               "failed_attempts": 0, "locked_until": ""}
    account.update(changes)
    return account


def sign_in(account=None, email="sam@example.com", password="Leicester1",
            session=None, now=NOW):
    account = make_account() if account is None else account
    session = {"email": "", "role": "", "pending": {}} \
        if session is None else session
    message = accounts.sign_in(email, password, [account], session, now)
    return message, account, session


class TestLockoutEndTime(unittest.TestCase):
    """B1 to B6: locked until 09:15, then the end of an hour."""

    def locked(self, until="2026-12-14 09:15"):
        return make_account(failed_attempts=3, locked_until=until)

    def test_b1_one_minute_before_end_is_locked(self):
        message, _, session = sign_in(self.locked(),
                                      now="2026-12-14 09:14")
        self.assertEqual(message, LOCKED + "2026-12-14 09:15")
        self.assertEqual(session["email"], "")

    def test_b2_exactly_at_end_is_unlocked(self):
        message, account, _ = sign_in(self.locked(),
                                      now="2026-12-14 09:15")
        self.assertEqual(message, "Signed in as Sam")
        self.assertEqual(account["locked_until"], "")

    def test_b3_one_minute_after_end_is_unlocked(self):
        message, _, _ = sign_in(self.locked(), now="2026-12-14 09:16")
        self.assertEqual(message, "Signed in as Sam")

    def test_b4_wrong_password_exactly_at_end_counts_from_one(self):
        message, account, _ = sign_in(self.locked(), password="wrong",
                                      now="2026-12-14 09:15")
        self.assertEqual(message, "Error: wrong password")
        self.assertEqual(account["failed_attempts"], 1)

    def test_b5_end_on_the_hour_one_minute_before(self):
        message, _, _ = sign_in(self.locked("2026-12-14 10:00"),
                                now="2026-12-14 09:59")
        self.assertEqual(message, LOCKED + "2026-12-14 10:00")

    def test_b6_end_on_the_hour_exactly(self):
        message, _, _ = sign_in(self.locked("2026-12-14 10:00"),
                                now="2026-12-14 10:00")
        self.assertEqual(message, "Signed in as Sam")


class TestWrongPasswordLimit(unittest.TestCase):
    """B7 to B11: 0, 1, 2 earlier failures (limit is 3 in total)."""

    def test_b7_zero_earlier_failures_not_locked(self):
        message, account, _ = sign_in(password="wrong")
        self.assertEqual(message, "Error: wrong password")
        self.assertEqual(account["locked_until"], "")

    def test_b8_one_earlier_failure_not_locked(self):
        message, account, _ = sign_in(make_account(failed_attempts=1),
                                      password="wrong")
        self.assertEqual(message, "Error: wrong password")
        self.assertEqual(account["failed_attempts"], 2)
        self.assertEqual(account["locked_until"], "")

    def test_b9_two_earlier_failures_locks_on_the_third(self):
        message, account, _ = sign_in(make_account(failed_attempts=2),
                                      password="wrong")
        self.assertEqual(message, LOCK_MSG)
        self.assertEqual(account["locked_until"], "2026-12-14 09:15")

    def test_b10_count_already_3_without_a_lock_still_locks(self):
        message, account, _ = sign_in(make_account(failed_attempts=3),
                                      password="wrong")
        self.assertEqual(message, LOCK_MSG)
        self.assertEqual(account["failed_attempts"], 4)

    def test_b11_correct_password_with_two_failures_clears_them(self):
        _, account, _ = sign_in(make_account(failed_attempts=2))
        self.assertEqual(account["failed_attempts"], 0)

    def test_b12_correct_password_with_one_failure_clears_it(self):
        _, account, _ = sign_in(make_account(failed_attempts=1))
        self.assertEqual(account["failed_attempts"], 0)

    def test_b13_correct_password_with_no_failures_stays_zero(self):
        _, account, _ = sign_in()
        self.assertEqual(account["failed_attempts"], 0)


class TestLockLengthAcrossCalendar(unittest.TestCase):
    """B14 to B18: the 15 minute lock when the clock rolls over."""

    def lock_from(self, now):
        _, account, _ = sign_in(make_account(failed_attempts=2),
                                password="wrong", now=now)
        return account["locked_until"]

    def test_b14_across_the_hour(self):
        self.assertEqual(self.lock_from("2026-12-14 09:45"),
                         "2026-12-14 10:00")

    def test_b15_across_midnight(self):
        self.assertEqual(self.lock_from("2026-12-14 23:50"),
                         "2026-12-15 00:05")

    def test_b16_across_new_year(self):
        self.assertEqual(self.lock_from("2026-12-31 23:50"),
                         "2027-01-01 00:05")

    def test_b17_across_end_of_february_not_leap_year(self):
        self.assertEqual(self.lock_from("2027-02-28 23:50"),
                         "2027-03-01 00:05")

    def test_b18_across_end_of_february_leap_year(self):
        self.assertEqual(self.lock_from("2028-02-28 23:50"),
                         "2028-02-29 00:05")

    def test_b19_lock_after_midnight_still_blocks_next_day(self):
        account = make_account(failed_attempts=3,
                               locked_until="2026-12-15 00:05")
        message, _, _ = sign_in(account, now="2026-12-14 23:59")
        self.assertEqual(message, LOCKED + "2026-12-15 00:05")


class TestEmailAndPasswordText(unittest.TestCase):
    """B20 to B30: empty, one character off, one character too long."""

    def test_b20_empty_email(self):
        self.assertEqual(sign_in(email="")[0],
                         "Error: there is no account with that email")

    def test_b21_spaces_only_email(self):
        self.assertEqual(sign_in(email="   ")[0],
                         "Error: there is no account with that email")

    def test_b22_email_one_character_short(self):
        self.assertEqual(sign_in(email="sam@example.co")[0],
                         "Error: there is no account with that email")

    def test_b23_email_one_character_extra(self):
        self.assertEqual(sign_in(email="sam@example.comm")[0],
                         "Error: there is no account with that email")

    def test_b24_empty_password(self):
        self.assertEqual(sign_in(password="")[0], "Error: wrong password")

    def test_b25_password_one_character_short(self):
        self.assertEqual(sign_in(password="Leicester")[0],
                         "Error: wrong password")

    def test_b26_password_one_character_extra(self):
        self.assertEqual(sign_in(password="Leicester1x")[0],
                         "Error: wrong password")

    def test_b27_password_with_trailing_space(self):
        self.assertEqual(sign_in(password="Leicester1 ")[0],
                         "Error: wrong password")

    def test_b28_password_one_letter_in_other_case(self):
        self.assertEqual(sign_in(password="leicester1")[0],
                         "Error: wrong password")

    def test_b29_empty_password_stored_and_typed(self):
        message, _, _ = sign_in(make_account(password=""), password="")
        self.assertEqual(message, "Signed in as Sam")

    def test_b30_email_with_spaces_either_side(self):
        self.assertEqual(sign_in(email=" sam@example.com ")[0],
                         "Signed in as Sam")


class TestSignedInEmail(unittest.TestCase):
    """B31 to B34: who is already signed in on this computer."""

    def test_b31_nobody_signed_in(self):
        self.assertEqual(sign_in(session={"email": ""})[0],
                         "Signed in as Sam")

    def test_b32_session_has_no_email_key_at_all(self):
        message, _, session = sign_in(session={})
        self.assertEqual(message, "Signed in as Sam")
        self.assertEqual(session["pending"], {})

    def test_b33_other_email_one_character_different(self):
        message, _, _ = sign_in(session={"email": "sam@example.co"})
        self.assertEqual(
            message, "Error: sam@example.co is signed in on this computer "
                     "and must sign out first")

    def test_b34_same_email_signed_in(self):
        self.assertEqual(
            sign_in(session={"email": "sam@example.com"})[0],
            "Signed in as Sam")


if __name__ == "__main__":
    unittest.main()