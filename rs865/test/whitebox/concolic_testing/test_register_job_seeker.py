"""WHITE-BOX TEST: CONCOLIC TESTING for US01 register_job_seeker.
Technique: concolic testing. Run 1 is a seed; each later run negates one
condition of the previous path and uses the solved values."""

import unittest
from unittest import mock

from jobfinder import accounts, find_account, has_required_characters
from jobfinder import is_valid_email

EXISTING = [{"id": "U1", "email": "sam@example.com"}]


def predicates(n, e, p, c, existing, blocked, save_works):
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



RUNS = [
    (1, 0, "Jo", "jo@example.com", "Maple2026", "Maple2026", True,
     "Account created for jo@example.com"),
    (2, 9, "Jo", "jo@example.com", "Maple2026", "Maple2026", False,
     "Error: the account could not be saved, please try again"),
    (3, 8, "Jo", "jo@example.com", "Maple2026", "Maple2027", True,
     "Error: the two passwords do not match"),
    (4, 7, "Jo", "jo@example.com", "Password1", "Password1", True,
     "Error: that password is too common, choose another"),
    (5, 6, "Jo", "maple@example.com", "Maple2026", "Maple2026", True,
     "Error: the password must not contain your email name"),
    (6, 5, "Jo", "jo@example.com", "maple2026", "maple2026", True,
     "Error: the password needs a capital letter, a small letter "
     "and a number"),
    (7, 4, "Jo", "jo@example.com", "Ab1", "Ab1", True,
     "Error: the password needs at least 8 characters"),
    (8, 3, "Jo", "sam@example.com", "Maple2026", "Maple2026", True,
     "Error: an account with that email already exists"),
    (9, 2, "Jo", "bad", "Maple2026", "Maple2026", True,
     "Error: that does not look like an email address"),
    (10, 1, "", "jo@example.com", "Maple2026", "Maple2026", True,
     "Error: please enter your name"),
]


class TestRegisterJobSeekerConcolic(unittest.TestCase):

    def check_run(self, number):
        for row in RUNS:
            if row[0] == number:
                break
        _, negated, n, e, p, c, save_works, expected = row
        with mock.patch("jobfinder.accounts.save_record",
                        return_value=save_works):
            message = accounts.register_job_seeker(
                n, e, p, c, list(EXISTING), accounts.COMMON_PASSWORDS)
        self.assertEqual(message, expected)

        values = predicates(n, e, p, c, EXISTING, accounts.COMMON_PASSWORDS,
                            save_works)
        if negated == 0:
            # run 1: the seed, every decision False
            self.assertTrue(all(not v for v in values))
        else:
            self.assertTrue(all(not v for v in values[:negated - 1]))
            self.assertTrue(values[negated - 1])

    def test_run_01_seed_success_path(self):
        self.check_run(1)

    def test_run_02_negate_P9(self):
        self.check_run(2)

    def test_run_03_negate_P8(self):
        self.check_run(3)

    def test_run_04_negate_P7(self):
        self.check_run(4)

    def test_run_05_negate_P6(self):
        self.check_run(5)

    def test_run_06_negate_P5(self):
        self.check_run(6)

    def test_run_07_negate_P4(self):
        self.check_run(7)

    def test_run_08_negate_P3(self):
        self.check_run(8)

    def test_run_09_negate_P2(self):
        self.check_run(9)

    def test_run_10_negate_P1(self):
        self.check_run(10)

    def test_ten_runs_reach_ten_different_results(self):
        messages = set()
        for row in RUNS:
            n, e, p, c, save_works = row[2:7]
            with mock.patch("jobfinder.accounts.save_record",
                            return_value=save_works):
                messages.add(accounts.register_job_seeker(
                    n, e, p, c, list(EXISTING), accounts.COMMON_PASSWORDS))
        self.assertEqual(len(messages), 10)


if __name__ == "__main__":
    unittest.main()