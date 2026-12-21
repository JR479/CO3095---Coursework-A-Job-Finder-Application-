"""WHITE-BOX TEST: LOOP TESTING for US03 complete_password_reset.
Technique: loop testing. Each loop is run with 0, 1, 2, a typical number
and many passes, and left early where it can exit early.
complete_password_reset has no loop of its own, so the loops tested are
in the helpers it calls:
    Loop 1  for record in reset_codes (_find_code, never exits early,
            the newest matching record wins)
    Loop 2  for account in accounts (find_account, exits early)
    Loop 3  for character in password (has_required_characters, inside
            is_strong_password)
    Loop 4  the while loop in next_id, and the for loop in find_by_id
            it calls (used by issue_reset_code)"""
import unittest
from unittest import mock

from jobfinder import accounts, find_account, has_required_characters, \
    next_id

NOW = "2026-12-14 09:00"
EXPIRES = "2026-12-14 09:30"
OK = "Password changed. You can now sign in"
UNKNOWN = "Error: that reset code is not recognised"
DIFFERENT = "Error: that reset code was sent to a different account"
WEAK = ("Error: the password needs 8 characters with a capital, a small "
        "letter and a number")


def make_codes(count, code="000000", email="sam@example.com"):
    """Records C1 ... CN, all with the same code."""
    return [{"id": "C%d" % (i + 1), "code": code, "email": email,
             "expires": EXPIRES, "used": False} for i in range(count)]


def make_accounts(count):
    """Accounts p1@x.com ... pN@x.com, all with the password Leicester1."""
    return [{"id": "U%d" % (i + 1), "name": "P%d" % (i + 1),
             "email": "p%d@x.com" % (i + 1), "password": "Leicester1",
             "failed_attempts": 0, "locked_until": ""}
            for i in range(count)]


def reset(accounts_list, codes, email="p1@x.com", code="123456",
          new="Maple2026"):
    with mock.patch("jobfinder.accounts.save_record", return_value=True):
        return accounts.complete_password_reset(
            email, code, new, new, accounts_list, codes, NOW)


def mine(email="p1@x.com", suffix=""):
    return {"id": "CX" + suffix, "code": "123456", "email": email,
            "expires": EXPIRES, "used": False}


class TestFindCodeLoop(unittest.TestCase):
    """Loop 1: for record in reset_codes (in _find_code)."""

    def test_zero_passes_empty_mailbox(self):
        self.assertEqual(reset(make_accounts(1), []), UNKNOWN)

    def test_one_pass_no_match(self):
        self.assertEqual(reset(make_accounts(1), make_codes(1)), UNKNOWN)

    def test_one_pass_match(self):
        codes = [mine()]
        self.assertEqual(reset(make_accounts(1), codes), OK)
        self.assertTrue(codes[0]["used"])

    def test_two_passes_match_on_second(self):
        codes = make_codes(1) + [mine()]
        self.assertEqual(reset(make_accounts(1), codes), OK)
        self.assertTrue(codes[1]["used"])
        self.assertFalse(codes[0]["used"])

    def test_two_passes_match_on_first_still_reads_the_second(self):
        codes = [mine()] + make_codes(1)
        self.assertEqual(reset(make_accounts(1), codes), OK)
        self.assertTrue(codes[0]["used"])

    def test_two_passes_both_match_newest_wins(self):
        codes = [mine(suffix="1"), mine(suffix="2")]
        self.assertEqual(reset(make_accounts(1), codes), OK)
        self.assertFalse(codes[0]["used"])
        self.assertTrue(codes[1]["used"])

    def test_typical_passes_match_in_the_middle(self):
        codes = make_codes(2) + [mine()] + make_codes(2)
        self.assertEqual(reset(make_accounts(1), codes), OK)
        self.assertTrue(codes[2]["used"])

    def test_many_passes_match_on_last(self):
        codes = make_codes(99) + [mine()]
        self.assertEqual(reset(make_accounts(1), codes), OK)
        self.assertTrue(codes[99]["used"])

    def test_many_passes_match_on_first_and_none_after(self):
        codes = [mine()] + make_codes(99)
        self.assertEqual(reset(make_accounts(1), codes), OK)
        self.assertTrue(codes[0]["used"])

    def test_many_passes_no_match(self):
        self.assertEqual(reset(make_accounts(1), make_codes(100)), UNKNOWN)

    def test_many_matches_use_the_newest_only(self):
        codes = [mine(suffix=str(i)) for i in range(50)]
        self.assertEqual(reset(make_accounts(1), codes), OK)
        self.assertEqual([r["used"] for r in codes],
                         [False] * 49 + [True])


class TestFindAccountLoop(unittest.TestCase):
    """Loop 2: for account in accounts (in find_account)."""

    def test_zero_passes_empty_list(self):
        self.assertEqual(reset([], [mine()]), DIFFERENT)

    def test_one_pass_no_match(self):
        self.assertEqual(reset(make_accounts(1), [mine("p9@x.com")],
                               email="p9@x.com"), DIFFERENT)

    def test_one_pass_match(self):
        self.assertEqual(reset(make_accounts(1), [mine()]), OK)

    def test_two_passes_match_on_second(self):
        accts = make_accounts(2)
        self.assertEqual(reset(accts, [mine("p2@x.com")],
                               email="p2@x.com"), OK)
        self.assertEqual(accts[1]["password"], "Maple2026")
        self.assertEqual(accts[0]["password"], "Leicester1")

    def test_two_passes_no_match(self):
        self.assertEqual(reset(make_accounts(2), [mine("p3@x.com")],
                               email="p3@x.com"), DIFFERENT)

    def test_typical_passes_match_in_the_middle(self):
        accts = make_accounts(5)
        self.assertEqual(reset(accts, [mine("p3@x.com")],
                               email="p3@x.com"), OK)
        self.assertEqual(accts[2]["password"], "Maple2026")

    def test_many_passes_match_on_last(self):
        accts = make_accounts(100)
        self.assertEqual(reset(accts, [mine("p100@x.com")],
                               email="p100@x.com"), OK)
        self.assertEqual(accts[99]["password"], "Maple2026")

    def test_many_passes_match_on_first_leaves_early(self):
        accts = make_accounts(100)
        self.assertEqual(reset(accts, [mine()]), OK)
        self.assertEqual(accts[0]["password"], "Maple2026")
        self.assertTrue(all(a["password"] == "Leicester1"
                            for a in accts[1:]))

    def test_many_passes_no_match(self):
        self.assertEqual(reset(make_accounts(100), [mine("p500@x.com")],
                               email="p500@x.com"), DIFFERENT)


class TestPasswordCharacterLoop(unittest.TestCase):
    """Loop 3: for character in password (in has_required_characters)."""

    def test_zero_passes_empty_password(self):
        self.assertFalse(has_required_characters(""))
        self.assertEqual(reset(make_accounts(1), [mine()], new=""), WEAK)

    def test_one_pass(self):
        self.assertFalse(has_required_characters("A"))

    def test_two_passes(self):
        self.assertFalse(has_required_characters("Ab"))

    def test_three_passes_just_enough_characters(self):
        self.assertTrue(has_required_characters("Ab1"))

    def test_typical_passes_the_last_character_completes_it(self):
        self.assertTrue(has_required_characters("abcdefgH1"))
        self.assertEqual(reset(make_accounts(1), [mine()],
                               new="abcdefg1H"), OK)

    def test_typical_passes_the_missing_type_never_comes(self):
        self.assertFalse(has_required_characters("abcdefgh1"))
        self.assertEqual(reset(make_accounts(1), [mine()],
                               new="abcdefgh1"), WEAK)

    def test_many_passes_complete_only_at_the_end(self):
        self.assertTrue(has_required_characters("a" * 198 + "A1"))
        self.assertEqual(reset(make_accounts(1), [mine()],
                               new="a" * 198 + "A1"), OK)

    def test_many_passes_missing_type(self):
        self.assertFalse(has_required_characters("a" * 200))
        self.assertEqual(reset(make_accounts(1), [mine()],
                               new="Aa" * 100), WEAK)


class TestNextIdLoop(unittest.TestCase):
    """Loop 4: the while loop in next_id (and find_by_id inside it),
    used when issue_reset_code adds a record to the mailbox."""

    def issue(self, box):
        accts = [{"id": "U1", "name": "Sam", "email": "sam@example.com",
                  "password": "Leicester1"}]
        code = accounts.issue_reset_code("sam@example.com", accts, box,
                                         NOW)
        return code, box[-1]

    def test_zero_passes_empty_mailbox(self):
        box = []
        self.assertEqual(self.issue(box)[1]["id"], "C1")
        self.assertEqual(next_id([], "C"), "C1")

    def test_zero_extra_passes_the_first_id_is_free(self):
        box = make_codes(3)
        self.assertEqual(self.issue(box)[1]["id"], "C4")

    def test_one_extra_pass_the_first_id_is_taken(self):
        box = [{"id": "C2"}]
        self.assertEqual(self.issue(box)[1]["id"], "C3")

    def test_two_extra_passes(self):
        box = [{"id": "C3"}, {"id": "C2"}]
        self.assertEqual(self.issue(box)[1]["id"], "C4")

    def test_many_extra_passes(self):
        box = [{"id": "C%d" % n} for n in range(2, 52)] + [{"id": "Z"}]
        self.assertEqual(self.issue(box)[1]["id"], "C52")

    def test_find_by_id_many_records_match_on_last(self):
        box = make_codes(100)
        self.assertEqual(self.issue(box)[1]["id"], "C101")


if __name__ == "__main__":
    unittest.main()