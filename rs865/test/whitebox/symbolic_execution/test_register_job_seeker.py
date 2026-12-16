"""WHITE-BOX TEST: SYMBOLIC EXECUTION for US01 register_job_seeker.
Technique: symbolic execution. One test per path of the symbolic tree
(P1 to P9 are the decisions, L1 to L10 the leaves). Inputs come from
solving each path condition."""

import unittest
from unittest import mock

from jobfinder import accounts, find_account, has_required_characters
from jobfinder import is_valid_email

EXISTING = [{"id": "U1", "email": "sam@example.com"}]


def predicates(n, e, p, c, existing, blocked, save_works):
    """Return [P1, ..., P9] for these inputs (True means taken)"""
    valid = is_valid_email(e.strip())
    username = e.split("@")[0].lower() if valid else ""
    return [
        n.strip() == "",
        not valid,
        valid and find_account(existing, e) is not None,
        len(p) < 8,
        not has_required_characters(p),
        valid and username in p.lower(),
        p.lower() in blocked,
        p != c,
        not save_works,
    ]



PATHS = [
    ("L1", "", "jo@example.com", "Maple2026", "Maple2026", True,
     "Error: please enter your name"),
    ("L2", "Jo", "bad", "Maple2026", "Maple2026", True,
     "Error: that does not look like an email address"),
    ("L3", "Jo", "sam@example.com", "Maple2026", "Maple2026", True,
     "Error: an account with that email already exists"),
    ("L4", "Jo", "jo@example.com", "Ab1", "Ab1", True,
     "Error: the password needs at least 8 characters"),
    ("L5", "Jo", "jo@example.com", "maplemaple", "maplemaple", True,
     "Error: the password needs a capital letter, a small letter "
     "and a number"),
    ("L6", "Jo", "maple@example.com", "Maple2026", "Maple2026", True,
     "Error: the password must not contain your email name"),
    ("L7", "Jo", "jo@example.com", "Password1", "Password1", True,
     "Error: that password is too common, choose another"),
    ("L8", "Jo", "jo@example.com", "Maple2026", "Maple2027", True,
     "Error: the two passwords do not match"),
    ("L9", "Jo", "jo@example.com", "Maple2026", "Maple2026", False,
     "Error: the account could not be saved, please try again"),
    ("L10", "Jo", "jo@example.com", "Maple2026", "Maple2026", True,
     "Account created for jo@example.com"),
]


class TestRegisterJobSeekerSymbolicExecution(unittest.TestCase):

    def run_path(self, leaf):
        for row in PATHS:
            if row[0] == leaf:
                break
        _, n, e, p, c, save_works, expected = row
        existing = list(EXISTING)
        with mock.patch("jobfinder.accounts.save_record",
                        return_value=save_works):
            message = accounts.register_job_seeker(
                n, e, p, c, existing, accounts.COMMON_PASSWORDS)
        self.assertEqual(message, expected)

        values = predicates(n, e, p, c, EXISTING, accounts.COMMON_PASSWORDS,
                            save_works)
        index = int(leaf[1:]) - 1
        self.assertTrue(all(not v for v in values[:index]))
        if index < 9:
            self.assertTrue(values[index])

    def test_path_L1_PC1(self):
        self.run_path("L1")

    def test_path_L2_PC2(self):
        self.run_path("L2")

    def test_path_L3_PC3(self):
        self.run_path("L3")

    def test_path_L4_PC4(self):
        self.run_path("L4")

    def test_path_L5_PC5(self):
        self.run_path("L5")

    def test_path_L6_PC6(self):
        self.run_path("L6")

    def test_path_L7_PC7(self):
        self.run_path("L7")

    def test_path_L8_PC8(self):
        self.run_path("L8")

    def test_path_L9_PC9(self):
        self.run_path("L9")

    def test_path_L10_PC10_success(self):
        self.run_path("L10")


if __name__ == "__main__":
    unittest.main()