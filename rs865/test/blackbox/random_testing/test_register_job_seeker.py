"""BLACK-BOX TEST: RANDOM TESTING for US01 register_job_seeker.
Technique: random testing with the input space constrained
Random inputs are made from small pools of useful pieces, with a fixed
seed so every run is the same. The oracle is a set of properties."""
import random
import unittest
from unittest import mock

from jobfinder import accounts

SEED = 2026
RUNS = 500

NAMES = ["", " ", "Jo", "Alex Brown", "  Sam  "]
LOCALS = ["jo", "maple", "sam", "a", "", "j o", "x.y"]
DOMAINS = ["example.com", "mail.co.uk", ".com", "example.", "examplecom",
           "a.b", "", "ex@mple.com"]
CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!"


def random_email(rng):
    """A mix of valid, invalid and already used emails."""
    if rng.random() < 0.15:
        return "SAM@example.com"
    return rng.choice(LOCALS) + rng.choice(["@", "@", "@", ""]) \
        + rng.choice(DOMAINS)


def random_password(rng):
    """Random length 0 to 14 from letters and digits, sometimes blocked."""
    if rng.random() < 0.1:
        return rng.choice(accounts.COMMON_PASSWORDS).capitalize()
    return "".join(rng.choice(CHARS) for _ in range(rng.randint(0, 14)))


def valid_inputs(rng):
    """Inputs that satisfy every rule, built on purpose (length 8 to 14)."""
    local = rng.choice(["zed", "kim", "ola"])
    password = "Aa1" + "".join(rng.choice("bcdfgh") for _ in
                               range(rng.randint(5, 11)))
    return rng.choice(["Jo", "Alex Brown"]), local + "@example.com", password


class TestRegisterJobSeekerRandom(unittest.TestCase):

    def setUp(self):
        patcher = mock.patch("jobfinder.accounts.save_record",
                             return_value=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def call(self, name, email, password, confirm, existing):
        return accounts.register_job_seeker(
            name, email, password, confirm, existing,
            accounts.COMMON_PASSWORDS)

    # Property: never crashes, always returns one of the known results,
    # and an error never changes the account list.
    def test_random_inputs_give_known_result_and_keep_list_safe(self):
        rng = random.Random(SEED)
        for _ in range(RUNS):
            existing = [{"id": "U1", "email": "sam@example.com"}]
            name, email = rng.choice(NAMES), random_email(rng)
            password = random_password(rng)
            confirm = password if rng.random() < 0.8 else password + "x"
            message = self.call(name, email, password, confirm, existing)
            self.assertIsInstance(message, str)
            if message.startswith("Account created for "):
                self.assertEqual(len(existing), 2)
            else:
                self.assertTrue(message.startswith("Error: "), message)
                self.assertEqual(len(existing), 1)

    # Property: if an account is created, every rule really holds.
    def test_random_successes_obey_every_rule(self):
        rng = random.Random(SEED)
        created = 0
        for _ in range(RUNS * 4):
            existing = [{"id": "U1", "email": "sam@example.com"}]
            name, email = rng.choice(NAMES), random_email(rng)
            password = random_password(rng)
            message = self.call(name, email, password, password, existing)
            if message.startswith("Account created for "):
                created += 1
                account = existing[-1]
                username = email.split("@")[0].lower()
                self.assertNotEqual(name.strip(), "")
                self.assertEqual(email.count("@"), 1)
                self.assertGreaterEqual(len(password), 8)
                self.assertTrue(any(c.isupper() for c in password))
                self.assertTrue(any(c.islower() for c in password))
                self.assertTrue(any(c.isdigit() for c in password))
                self.assertNotIn(username, password.lower())
                self.assertNotIn(password.lower(), accounts.COMMON_PASSWORDS)
                self.assertEqual(account["email"], email.lower())
        self.assertGreater(created, 0)   # the random inputs do get through

    # Property: inputs built to satisfy every rule always create an account.
    def test_random_valid_inputs_always_create_an_account(self):
        rng = random.Random(SEED)
        for _ in range(RUNS):
            existing = [{"id": "U1", "email": "sam@example.com"}]
            name, email, password = valid_inputs(rng)
            message = self.call(name, email, password, password, existing)
            self.assertEqual(message, "Account created for " + email)


if __name__ == "__main__":
    unittest.main()