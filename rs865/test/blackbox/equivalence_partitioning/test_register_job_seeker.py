"""BLACK-BOX TEST: EQUIVALENCE PARTITIONING for US01 register_job_seeker.
Technique: equivalence partitioning. One test per class of valid and
invalid input, with only one input made invalid at a time."""

import unittest
from unittest import mock

from jobfinder import accounts

# Valid values used whenever an input is not the one being tested.
NAME = "Jo Smith"
EMAIL = "jo@example.com"
PASSWORD = "Maple2026"


class TestRegisterJobSeekerEquivalencePartitioning(unittest.TestCase):

    def setUp(self):
        """Runs before every test: a fresh list with one existing account."""
        self.accounts = [{"id": "U1", "email": "sam@example.com"}]
        # Replace the real save so the tests never touch data.json.
        patcher = mock.patch("jobfinder.accounts.save_record",
                             return_value=True)
        self.save = patcher.start()
        self.addCleanup(patcher.stop)

    def register(self, name=NAME, email=EMAIL, password=PASSWORD,
                 confirm=None):
        """Call the function. By default every input is valid."""
        if confirm is None:
            confirm = password
        return accounts.register_job_seeker(
            name, email, password, confirm, self.accounts,
            accounts.COMMON_PASSWORDS)



    def test_all_valid_creates_account(self):
        message = self.register()
        self.assertEqual(message, "Account created for jo@example.com")
        self.assertEqual(len(self.accounts), 2)
        self.assertEqual(self.accounts[-1]["id"], "U2")
        self.assertEqual(self.accounts[-1]["role"], "seeker")
        self.save.assert_called_once()



    def test_I1_name_empty(self):
        self.assertEqual(self.register(name=""),
                         "Error: please enter your name")

    def test_I2_name_only_spaces(self):
        self.assertEqual(self.register(name="   "),
                         "Error: please enter your name")



    def check_bad_email(self, email):
        self.assertEqual(self.register(email=email),
                         "Error: that does not look like an email address")

    def test_I3_email_no_at_sign(self):
        self.check_bad_email("joexample.com")

    def test_I4_email_two_at_signs(self):
        self.check_bad_email("jo@@example.com")

    def test_I5_email_nothing_before_at(self):
        self.check_bad_email("@example.com")

    def test_I6_email_no_dot_in_domain(self):
        self.check_bad_email("jo@examplecom")

    def test_I7_email_domain_starts_with_dot(self):
        self.check_bad_email("jo@.com")

    def test_I8_email_domain_ends_with_dot(self):
        self.check_bad_email("jo@example.")

    def test_I9_email_contains_space(self):
        self.check_bad_email("j o@example.com")

    def test_I10_email_already_registered_any_case(self):
        self.assertEqual(self.register(email="SAM@example.com"),
                         "Error: an account with that email already exists")



    def test_I11_password_too_short(self):
        self.assertEqual(self.register(password="Ab1"),
                         "Error: the password needs at least 8 characters")

    def check_missing_type(self, password):
        self.assertEqual(
            self.register(password=password),
            "Error: the password needs a capital letter, a small "
            "letter and a number")

    def test_I12_password_no_capital(self):
        self.check_missing_type("maple2026")

    def test_I13_password_no_small_letter(self):
        self.check_missing_type("MAPLE2026")

    def test_I14_password_no_digit(self):
        self.check_missing_type("MapleSyrup")

    def test_I15_password_contains_email_username(self):
        # the username is "maple", which is inside "Maple2026"
        self.assertEqual(self.register(email="maple@example.com"),
                         "Error: the password must not contain your "
                         "email name")

    def test_I16_password_on_blocked_list(self):
        # "Password1" in lower case is "password1", which is blocked
        self.assertEqual(self.register(password="Password1"),
                         "Error: that password is too common, "
                         "choose another")


    def test_I17_confirmation_differs(self):
        self.assertEqual(self.register(confirm="Maple2027"),
                         "Error: the two passwords do not match")

    def test_I18_save_fails_account_not_kept(self):
        self.save.return_value = False
        self.assertEqual(self.register(),
                         "Error: the account could not be saved, "
                         "please try again")
        self.assertEqual(len(self.accounts), 1)   # the new one was removed


if __name__ == "__main__":
    unittest.main()