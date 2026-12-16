"""BLACK-BOX TEST: BOUNDARY VALUE ANALYSIS for US01 register_job_seeker.
Technique: boundary value analysis. Tests just below, on and just above
each edge (password length 8, name length, email shape)."""

import unittest
from unittest import mock

from jobfinder import accounts

NAME = "Jo Smith"
EMAIL = "jo@example.com"
PASSWORD = "Maple2026"

LENGTH_ERROR = "Error: the password needs at least 8 characters"
TYPE_ERROR = ("Error: the password needs a capital letter, a small "
              "letter and a number")
EMAIL_ERROR = "Error: that does not look like an email address"
NAME_ERROR = "Error: please enter your name"
USERNAME_ERROR = "Error: the password must not contain your email name"
BLOCKED_ERROR = "Error: that password is too common, choose another"


class TestRegisterJobSeekerBoundaryValues(unittest.TestCase):

    def setUp(self):
        self.accounts = [{"id": "U1", "email": "sam@example.com"}]
        patcher = mock.patch("jobfinder.accounts.save_record",
                             return_value=True)
        self.save = patcher.start()
        self.addCleanup(patcher.stop)

    def register(self, name=NAME, email=EMAIL, password=PASSWORD,
                 confirm=None, blocked=None, existing=None):
        """Call the function. By default every input is valid."""
        if confirm is None:
            confirm = password
        if blocked is None:
            blocked = accounts.COMMON_PASSWORDS
        if existing is None:
            existing = self.accounts
        return accounts.register_job_seeker(name, email, password, confirm,
                                            existing, blocked)

    # password length: the minimum is 8

    def test_length_0_rejected(self):
        self.assertEqual(self.register(password=""), LENGTH_ERROR)

    def test_length_1_rejected(self):
        self.assertEqual(self.register(password="A"), LENGTH_ERROR)

    def test_length_7_just_below_minimum_rejected(self):
        self.assertEqual(self.register(password="Maple20"), LENGTH_ERROR)

    def test_length_8_exactly_minimum_accepted(self):
        self.assertEqual(self.register(password="Maple202"),
                         "Account created for jo@example.com")

    def test_length_9_just_above_minimum_accepted(self):
        self.assertEqual(self.register(password="Maple2026"),
                         "Account created for jo@example.com")

    def test_length_200_very_long_accepted(self):
        long_password = "Maple2026" + "x" * 191
        self.assertEqual(len(long_password), 200)
        self.assertEqual(self.register(password=long_password),
                         "Account created for jo@example.com")

    # smallest amount of each character type: exactly one

    def test_exactly_one_capital_accepted(self):
        self.assertEqual(self.register(password="Mapleabc1"),
                         "Account created for jo@example.com")

    def test_exactly_one_small_letter_accepted(self):
        self.assertEqual(self.register(password="MAPLEs2026"),
                         "Account created for jo@example.com")

    def test_exactly_one_digit_accepted(self):
        self.assertEqual(self.register(password="Maplesyrup1"),
                         "Account created for jo@example.com")

    def test_zero_digits_just_below_one_rejected(self):
        self.assertEqual(self.register(password="Maplesyrup"), TYPE_ERROR)

    # name length

    def test_name_length_0_rejected(self):
        self.assertEqual(self.register(name=""), NAME_ERROR)

    def test_name_one_space_rejected(self):
        self.assertEqual(self.register(name=" "), NAME_ERROR)

    def test_name_length_1_accepted(self):
        self.assertEqual(self.register(name="J"),
                         "Account created for jo@example.com")

    def test_name_length_2_accepted(self):
        self.assertEqual(self.register(name="Jo"),
                         "Account created for jo@example.com")

    # email: the edges of a valid shape

    def test_email_shortest_valid_accepted(self):
        self.assertEqual(self.register(email="j@a.b"),
                         "Account created for j@a.b")

    def test_email_zero_at_signs_rejected(self):
        self.assertEqual(self.register(email="joa.b"), EMAIL_ERROR)

    def test_email_two_at_signs_rejected(self):
        self.assertEqual(self.register(email="jo@@a.b"), EMAIL_ERROR)

    def test_email_nothing_before_at_rejected(self):
        self.assertEqual(self.register(email="@a.b"), EMAIL_ERROR)

    def test_email_domain_without_dot_rejected(self):
        self.assertEqual(self.register(email="jo@ab"), EMAIL_ERROR)

    def test_email_dot_first_in_domain_rejected(self):
        self.assertEqual(self.register(email="jo@.b"), EMAIL_ERROR)

    def test_email_dot_last_in_domain_rejected(self):
        self.assertEqual(self.register(email="jo@a."), EMAIL_ERROR)

    # password contains the email username

    def test_username_at_start_of_password_rejected(self):
        self.assertEqual(self.register(email="map@example.com"),
                         USERNAME_ERROR)

    def test_username_in_middle_of_password_rejected(self):
        self.assertEqual(self.register(email="apl@example.com"),
                         USERNAME_ERROR)

    def test_username_at_end_of_password_rejected(self):
        self.assertEqual(self.register(email="026@example.com"),
                         USERNAME_ERROR)

    def test_username_is_the_whole_password_rejected(self):
        self.assertEqual(self.register(email="maple2026@example.com"),
                         USERNAME_ERROR)

    def test_username_one_letter_different_accepted(self):
        # "maplf" is NOT inside "maple2026"
        self.assertEqual(self.register(email="maplf@example.com"),
                         "Account created for maplf@example.com")

    # blocked list size

    def test_blocked_list_empty_password_accepted(self):
        self.assertEqual(self.register(password="Password1", blocked=[]),
                         "Account created for jo@example.com")

    def test_blocked_list_one_entry_matching_rejected(self):
        self.assertEqual(
            self.register(password="Password1", blocked=["password1"]),
            BLOCKED_ERROR)

    def test_blocked_match_is_last_entry_rejected(self):
        self.assertEqual(
            self.register(password="Password1",
                          blocked=["aaa", "bbb", "password1"]),
            BLOCKED_ERROR)

    def test_blocked_list_near_match_accepted(self):
        self.assertEqual(
            self.register(password="Password12", blocked=["password1"]),
            "Account created for jo@example.com")

    # existing accounts list

    def test_no_existing_accounts_first_id_is_U1(self):
        empty = []
        message = self.register(existing=empty)
        self.assertEqual(message, "Account created for jo@example.com")
        self.assertEqual(empty[0]["id"], "U1")


if __name__ == "__main__":
    unittest.main()