"""WHITE-BOX TEST: STATEMENT COVERAGE for US01 register_job_seeker.
Technique: statement coverage. Every statement must run at least once.
Each `return` line sits behind its own `if`, so each needs its own test."""
import unittest
from unittest import mock

from jobfinder import accounts


class TestRegisterJobSeekerStatementCoverage(unittest.TestCase):

    def setUp(self):
        self.accounts = [{"id": "U1", "email": "sam@example.com"}]
        patcher = mock.patch("jobfinder.accounts.save_record",
                             return_value=True)
        self.save = patcher.start()
        self.addCleanup(patcher.stop)

    def register(self, name="Jo Smith", email="jo@example.com",
                 password="Maple2026", confirm=None):
        if confirm is None:
            confirm = password
        return accounts.register_job_seeker(
            name, email, password, confirm, self.accounts,
            accounts.COMMON_PASSWORDS)

    # Runs the lines that build the account, add it and return "created".
    def test_stmt_create_account(self):
        self.assertEqual(self.register(),
                         "Account created for jo@example.com")

    # Runs the return inside each `if`, one test per return statement.
    def test_stmt_return_name_error(self):
        self.assertEqual(self.register(name=""),
                         "Error: please enter your name")

    def test_stmt_return_email_error(self):
        self.assertEqual(self.register(email="bad"),
                         "Error: that does not look like an email address")

    def test_stmt_return_duplicate_error(self):
        self.assertEqual(self.register(email="sam@example.com"),
                         "Error: an account with that email already exists")

    def test_stmt_return_length_error(self):
        self.assertEqual(self.register(password="Ab1"),
                         "Error: the password needs at least 8 characters")

    def test_stmt_return_character_type_error(self):
        self.assertEqual(self.register(password="maple2026"),
                         "Error: the password needs a capital letter, a "
                         "small letter and a number")

    def test_stmt_return_username_error(self):
        self.assertEqual(self.register(email="maple@example.com"),
                         "Error: the password must not contain your "
                         "email name")

    def test_stmt_return_blocked_error(self):
        self.assertEqual(self.register(password="Password1"),
                         "Error: that password is too common, "
                         "choose another")

    def test_stmt_return_confirmation_error(self):
        self.assertEqual(self.register(confirm="Maple2027"),
                         "Error: the two passwords do not match")

    # Runs accounts.remove(...) and the return inside the save check.
    def test_stmt_remove_account_when_save_fails(self):
        self.save.return_value = False
        self.assertEqual(self.register(),
                         "Error: the account could not be saved, "
                         "please try again")
        self.assertEqual(len(self.accounts), 1)

    # Runs the single statement in new_profile.
    def test_stmt_new_profile(self):
        profile = accounts.new_profile({"id": "U5", "email": "a@b.com",
                                        "name": "Al"})
        self.assertEqual(profile["id"], "U5")


if __name__ == "__main__":
    unittest.main()