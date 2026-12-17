"""WHITE-BOX TEST: LOOP TESTING for US01 register_job_seeker.
Technique: loop testing. Each loop is run with 0, 1, 2,
a typical number and many passes, and left early where it can exit
early. register_job_seeker has no loop of its own, so the loops tested
are in the helpers it calls: find_account, has_required_characters,
next_id and the find_by_id loop inside next_id."""
import unittest
from unittest import mock

from jobfinder import accounts, find_account, has_required_characters, \
    next_id


def make_accounts(count, start=1):
    """A list of accounts a1@x.com, a2@x.com ... with ids U<start>..."""
    return [{"id": "U%d" % (start + i), "email": "a%d@x.com" % (start + i)}
            for i in range(count)]


def register(accounts_list, email="jo@example.com", password="Abcdefg1"):
    with mock.patch("jobfinder.accounts.save_record", return_value=True):
        return accounts.register_job_seeker(
            "Jo Smith", email, password, password, accounts_list,
            accounts.COMMON_PASSWORDS)


class TestFindAccountLoop(unittest.TestCase):
    """Loop 1: for account in accounts (in find_account)."""

    def test_zero_passes_empty_list(self):
        self.assertTrue(register([]).startswith("Account created"))

    def test_one_pass_no_match(self):
        self.assertTrue(register(make_accounts(1)).startswith("Account"))

    def test_one_pass_match_leaves_early(self):
        self.assertEqual(
            register(make_accounts(1), email="a1@x.com"),
            "Error: an account with that email already exists")

    def test_two_passes_no_match(self):
        self.assertTrue(register(make_accounts(2)).startswith("Account"))

    def test_typical_passes_no_match(self):
        self.assertTrue(register(make_accounts(5)).startswith("Account"))

    def test_many_passes_match_on_last(self):
        self.assertEqual(
            register(make_accounts(100), email="a100@x.com"),
            "Error: an account with that email already exists")

    def test_match_on_first_of_many_leaves_early(self):
        self.assertEqual(
            register(make_accounts(100), email="a1@x.com"),
            "Error: an account with that email already exists")

    def test_find_account_directly(self):
        self.assertIsNone(find_account([], "a@x.com"))
        self.assertIsNone(find_account(make_accounts(3), "z@x.com"))
        self.assertEqual(find_account(make_accounts(3), " A2@X.COM ")["id"],
                         "U2")


class TestPasswordCharacterLoop(unittest.TestCase):
    """Loop 2: for character in password (in has_required_characters)."""

    # The length rule runs first, so register never gives this loop
    # fewer than 8 passes. 0 and 1 pass are tested on the helper alone.
    def test_zero_passes_empty_password(self):
        self.assertFalse(has_required_characters(""))

    def test_one_pass(self):
        self.assertFalse(has_required_characters("A"))

    def test_two_passes(self):
        self.assertFalse(has_required_characters("Aa"))

    def test_three_passes_all_types_is_enough(self):
        self.assertTrue(has_required_characters("Aa1"))

    def test_eight_passes_through_register(self):
        self.assertTrue(register([], password="Abcdefg1")
                        .startswith("Account"))

    def test_many_passes_through_register(self):
        self.assertTrue(register([], password="Ab1" + "x" * 197)
                        .startswith("Account"))

    def test_type_found_only_on_last_pass(self):
        self.assertTrue(has_required_characters("a" * 50 + "A" * 50 + "1"))
        self.assertFalse(has_required_characters("a" * 50 + "A" * 50))


class TestNextIdLoop(unittest.TestCase):
    """Loop 3: while the id is taken (in next_id, with find_by_id's
    for loop running inside it)."""

    def new_id(self, accounts_list):
        register(accounts_list)
        return accounts_list[-1]["id"]

    def test_zero_iterations_empty_list(self):
        self.assertEqual(self.new_id([]), "U1")

    def test_zero_iterations_ids_in_step(self):
        self.assertEqual(self.new_id(make_accounts(3)), "U4")

    def test_one_iteration(self):
        # one record with id U2: U2 is taken, so U3 is used
        self.assertEqual(self.new_id([{"id": "U2", "email": "q@x.com"}]),
                         "U3")

    def test_two_iterations(self):
        # ids U3, U4: U3 and U4 are taken, so U5 is used
        self.assertEqual(
            self.new_id(make_accounts(2, start=3)), "U5")

    def test_many_iterations(self):
        # ids U11 to U20 are taken, so U21 is used after 10 iterations
        self.assertEqual(self.new_id(make_accounts(10, start=11)), "U21")

    def test_next_id_directly(self):
        self.assertEqual(next_id([], "U"), "U1")
        self.assertEqual(next_id([{"id": "U1"}, {"id": "U3"}], "U"), "U4")
        self.assertEqual(next_id([{"id": "V1"}], "U"), "U2")


if __name__ == "__main__":
    unittest.main()