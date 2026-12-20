"""WHITE-BOX TEST: BRANCH COVERAGE for US01 register_job_seeker.
Technique: branch coverage. Every `if` is made true once and false once."""


import unittest
from unittest import mock

from jobfinder import accounts


class TestRegisterJobSeekerBranchCoverage(unittest.TestCase):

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

    # False branch of every decision: nothing fails, account is created.
    def test_branch_all_decisions_false(self):
        self.assertEqual(self.register(),
                         "Account created for jo@example.com")

    # True branch of decision 1 (name is empty).
    def test_branch_1_true_name_empty(self):
        self.assertEqual(self.register(name=" "),
                         "Error: please enter your name")

    # True branch of decision 2 (email is not valid).
    def test_branch_2_true_email_invalid(self):
        self.assertEqual(self.register(email="bad"),
                         "Error: that does not look like an email address")

    # True branch of decision 3 (email already registered).
    def test_branch_3_true_email_exists(self):
        self.assertEqual(self.register(email="sam@example.com"),
                         "Error: an account with that email already exists")

    # True branch of decision 4 (password too short).
    def test_branch_4_true_password_short(self):
        self.assertEqual(self.register(password="Ab1"),
                         "Error: the password needs at least 8 characters")

    # True branch of decision 5 (missing character type).
    def test_branch_5_true_missing_character_type(self):
        self.assertEqual(self.register(password="maple2026"),
                         "Error: the password needs a capital letter, a "
                         "small letter and a number")

    # True branch of decision 6 (password contains the email username).
    def test_branch_6_true_contains_username(self):
        self.assertEqual(self.register(email="maple@example.com"),
                         "Error: the password must not contain your "
                         "email name")

    # True branch of decision 7 (password on the blocked list).
    def test_branch_7_true_blocked_password(self):
        self.assertEqual(self.register(password="Password1"),
                         "Error: that password is too common, "
                         "choose another")

    # True branch of decision 8 (confirmation differs).
    def test_branch_8_true_confirmation_differs(self):
        self.assertEqual(self.register(confirm="Maple2027"),
                         "Error: the two passwords do not match")

    # True branch of decision 9 (saving fails).
    def test_branch_9_true_save_fails(self):
        self.save.return_value = False
        self.assertEqual(self.register(),
                         "Error: the account could not be saved, "
                         "please try again")
        self.assertEqual(len(self.accounts), 1)

    # The helper in the same file (it has no branches, one statement).
    def test_new_profile_is_empty_profile(self):
        profile = accounts.new_profile({"id": "U5", "email": "a@b.com",
                                        "name": "Al"})
        self.assertEqual(profile["id"], "U5")
        self.assertEqual(profile["jobs"], [])
        self.assertEqual(profile["revision"], 1)


if __name__ == "__main__":
    unittest.main()