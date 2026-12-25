"""BLACK-BOX TEST: CATEGORY PARTITION for US01 register_job_seeker.
Technique: category partition . The categories, choices
and constraints are in register_job_seeker_spec.txt. TSLgenerator turned
them into 13 test frames (register_job_seeker_frames.tsl). Each test
below is one frame, named by its Test Case number."""
import unittest
from unittest import mock

from jobfinder import accounts

EXISTING = [{"id": "U1", "email": "sam@example.com"}]
OK = "Account created for jo@example.com"


def register(name="Jo Smith", email="jo@example.com", password="Abcdefg1",
             confirm=None, saves=True):
    """Call the function with valid defaults; each frame changes one."""
    accounts_list = [dict(a) for a in EXISTING]
    confirm = password if confirm is None else confirm
    with mock.patch("jobfinder.accounts.save_record", return_value=saves):
        message = accounts.register_job_seeker(
            name, email, password, confirm, accounts_list,
            accounts.COMMON_PASSWORDS)
    return message, accounts_list


class TestRegisterJobSeekerCategoryPartition(unittest.TestCase):

    # Frames 1, 3: [single] choices, tested once on their own
    def test_frame_01_padded_name(self):
        message, saved = register(name="  Jo Smith ")
        self.assertEqual(message, OK)
        self.assertEqual(saved[-1]["name"], "Jo Smith")

    def test_frame_03_mixed_case_email(self):
        message, saved = register(email="Jo@Example.COM")
        self.assertEqual(message, OK)
        self.assertEqual(saved[-1]["email"], "jo@example.com")

    # Frames 2, 4 to 11: [error] choices, one frame each
    def test_frame_02_blank_name(self):
        self.assertEqual(register(name="")[0],
                         "Error: please enter your name")

    def test_frame_04_malformed_email(self):
        self.assertEqual(register(email="bad")[0],
                         "Error: that does not look like an email address")

    def test_frame_05_registered_email(self):
        self.assertEqual(register(email="sam@example.com")[0],
                         "Error: an account with that email already exists")

    def test_frame_06_password_under_8(self):
        self.assertEqual(register(password="Abcde1x")[0],
                         "Error: the password needs at least 8 characters")

    def test_frame_07_missing_character_type(self):
        self.assertEqual(
            register(password="abcdefg1")[0],
            "Error: the password needs a capital letter, a small letter "
            "and a number")

    def test_frame_08_email_name_in_password(self):
        self.assertEqual(
            register(password="JoAbcde1")[0],
            "Error: the password must not contain your email name")

    def test_frame_09_blocked_password(self):
        self.assertEqual(
            register(password="Password1")[0],
            "Error: that password is too common, choose another")

    def test_frame_10_confirmation_differs(self):
        self.assertEqual(register(confirm="Different1")[0],
                         "Error: the two passwords do not match")

    def test_frame_11_save_fails(self):
        self.assertEqual(
            register(saves=False)[0],
            "Error: the account could not be saved, please try again")

    # Frames 12, 13: the combined valid frames
    def test_frame_12_valid_exactly_8(self):
        message, saved = register(password="Abcdefg1")
        self.assertEqual(message, OK)
        self.assertEqual(len(saved), 2)

    def test_frame_13_valid_longer_than_8(self):
        message, saved = register(password="Abcdefgh12345")
        self.assertEqual(message, OK)
        self.assertEqual(len(saved), 2)


if __name__ == "__main__":
    unittest.main()
