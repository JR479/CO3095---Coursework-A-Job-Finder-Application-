"""WHITE-BOX TEST: CONDITION TESTING for US01 register_job_seeker.
Technique: condition testing. Each part of each condition, including the
ones in is_valid_email, is made true and false."""

import unittest
from unittest import mock

from jobfinder import accounts

GOOD_EMAIL_MESSAGE = "Account created for jo@example.com"
EMAIL_ERROR = "Error: that does not look like an email address"
TYPE_ERROR = ("Error: the password needs a capital letter, a small "
              "letter and a number")


class TestRegisterJobSeekerConditionTesting(unittest.TestCase):

    def setUp(self):
        self.accounts = [{"id": "U1", "email": "sam@example.com"}]
        patcher = mock.patch("jobfinder.accounts.save_record",
                             return_value=True)
        self.save = patcher.start()
        self.addCleanup(patcher.stop)

    def register(self, name="Jo Smith", email="jo@example.com",
                 password="Maple2026", confirm=None, existing=None):
        if confirm is None:
            confirm = password
        if existing is None:
            existing = self.accounts
        return accounts.register_job_seeker(
            name, email, password, confirm, existing,
            accounts.COMMON_PASSWORDS)



    def test_all_conditions_false(self):
        self.assertEqual(self.register(), GOOD_EMAIL_MESSAGE)



    def test_A1_true_name_is_blank(self):
        self.assertEqual(self.register(name="  "),
                         "Error: please enter your name")

    def test_A2_true_email_not_valid(self):
        self.assertEqual(self.register(email="nope"), EMAIL_ERROR)

    def test_A3_true_account_exists(self):
        self.assertEqual(self.register(email="Sam@Example.com"),
                         "Error: an account with that email already exists")

    def test_A4_true_password_too_short(self):
        self.assertEqual(self.register(password="Ab1"),
                         "Error: the password needs at least 8 characters")

    def test_A5_true_missing_character_type(self):
        self.assertEqual(self.register(password="maple2026"), TYPE_ERROR)

    def test_A6_true_password_contains_username(self):
        self.assertEqual(self.register(email="maple@example.com"),
                         "Error: the password must not contain your "
                         "email name")

    def test_A7_true_password_blocked(self):
        self.assertEqual(self.register(password="Password1"),
                         "Error: that password is too common, "
                         "choose another")

    def test_A8_true_confirmation_differs(self):
        self.assertEqual(self.register(confirm="Maple2027"),
                         "Error: the two passwords do not match")

    def test_A9_true_save_fails(self):
        self.save.return_value = False
        self.assertEqual(self.register(),
                         "Error: the account could not be saved, "
                         "please try again")



    def test_B1_true_email_has_space(self):
        self.assertEqual(self.register(email="j o@example.com"),
                         EMAIL_ERROR)

    def test_B2_true_email_has_two_at_signs(self):
        self.assertEqual(self.register(email="jo@@example.com"),
                         EMAIL_ERROR)

    def test_B2_true_email_has_no_at_sign(self):
        self.assertEqual(self.register(email="joexample.com"), EMAIL_ERROR)

    def test_B3_true_nothing_before_at(self):
        self.assertEqual(self.register(email="@example.com"), EMAIL_ERROR)

    def test_B4_true_no_dot_in_domain(self):
        self.assertEqual(self.register(email="jo@examplecom"), EMAIL_ERROR)

    def test_B5_true_domain_starts_with_dot(self):
        self.assertEqual(self.register(email="jo@.com"), EMAIL_ERROR)

    def test_B6_true_domain_ends_with_dot(self):
        self.assertEqual(self.register(email="jo@example."), EMAIL_ERROR)



    def test_C1_never_true_no_capital(self):
        self.assertEqual(self.register(password="maple2026"), TYPE_ERROR)

    def test_C2_never_true_no_small_letter(self):
        self.assertEqual(self.register(password="MAPLE2026"), TYPE_ERROR)

    def test_C3_never_true_no_digit(self):
        self.assertEqual(self.register(password="MapleSyrup"), TYPE_ERROR)



    def test_D1_false_for_other_accounts_true_for_matching_one(self):
        several = [{"id": "U1", "email": "a@example.com"},
                   {"id": "U2", "email": "jo@example.com"}]
        self.assertEqual(self.register(existing=several),
                         "Error: an account with that email already exists")

    def test_E1_true_id_already_used_so_next_id_is_skipped(self):
        taken = [{"id": "U2", "email": "sam@example.com"}]
        self.assertEqual(self.register(existing=taken), GOOD_EMAIL_MESSAGE)
        self.assertEqual(taken[-1]["id"], "U3")


if __name__ == "__main__":
    unittest.main()