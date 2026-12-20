"""WHITE-BOX TEST: LOOP TESTING for US02 sign_in.
Technique: loop testing. Each loop is run with 0, 1, 2, a typical number
and many passes, and left early where it can exit early. sign_in has no
loop of its own (and add_minutes has none), so the loop tested is the
one in the helper it calls: find_account, which goes through the list of
accounts until the email matches."""
import unittest

from jobfinder import accounts, find_account

NOW = "2026-12-14 09:00"


def make_accounts(count):
    """Accounts p1@x.com ... pN@x.com, all with the password Leicester1."""
    return [{"id": "U%d" % (i + 1), "name": "P%d" % (i + 1),
             "email": "p%d@x.com" % (i + 1), "password": "Leicester1",
             "role": "seeker", "verified": True, "disabled": False,
             "failed_attempts": 0, "locked_until": ""}
            for i in range(count)]


def sign_in(accounts_list, email, password="Leicester1"):
    session = {"email": "", "role": "", "pending": {}}
    message = accounts.sign_in(email, password, accounts_list, session, NOW)
    return message, session


class TestFindAccountLoop(unittest.TestCase):
    """Loop: for account in accounts (in find_account)."""

    def test_zero_passes_empty_list(self):
        self.assertEqual(sign_in([], "p1@x.com")[0],
                         "Error: there is no account with that email")

    def test_one_pass_no_match(self):
        self.assertEqual(sign_in(make_accounts(1), "p9@x.com")[0],
                         "Error: there is no account with that email")

    def test_one_pass_match(self):
        self.assertEqual(sign_in(make_accounts(1), "p1@x.com")[0],
                         "Signed in as P1")

    def test_two_passes_match_on_second(self):
        message, session = sign_in(make_accounts(2), "p2@x.com")
        self.assertEqual(message, "Signed in as P2")
        self.assertEqual(session["email"], "p2@x.com")

    def test_two_passes_no_match(self):
        self.assertEqual(sign_in(make_accounts(2), "p3@x.com")[0],
                         "Error: there is no account with that email")

    def test_typical_passes_match_in_the_middle(self):
        self.assertEqual(sign_in(make_accounts(5), "p3@x.com")[0],
                         "Signed in as P3")

    def test_many_passes_match_on_last(self):
        self.assertEqual(sign_in(make_accounts(100), "p100@x.com")[0],
                         "Signed in as P100")

    def test_many_passes_no_match(self):
        self.assertEqual(sign_in(make_accounts(100), "p101@x.com")[0],
                         "Error: there is no account with that email")

    def test_many_accounts_match_on_first_leaves_early(self):
        message, _ = sign_in(make_accounts(100), "p1@x.com")
        self.assertEqual(message, "Signed in as P1")

    def test_only_the_matching_account_is_changed(self):
        people = make_accounts(5)
        sign_in(people, "p3@x.com", password="wrong")
        self.assertEqual([p["failed_attempts"] for p in people],
                         [0, 0, 1, 0, 0])

    def test_same_email_twice_uses_the_first(self):
        people = make_accounts(3)
        people[2]["email"] = "p1@x.com"
        self.assertEqual(sign_in(people, "p1@x.com")[0], "Signed in as P1")

    def test_find_account_directly(self):
        self.assertIsNone(find_account([], "a@x.com"))
        self.assertEqual(find_account(make_accounts(3), " P2@X.com ")["id"],
                         "U2")
        self.assertIsNone(find_account(make_accounts(3), "p4@x.com"))


if __name__ == "__main__":
    unittest.main()