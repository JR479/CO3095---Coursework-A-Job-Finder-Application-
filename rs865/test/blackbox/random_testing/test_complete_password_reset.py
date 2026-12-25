"""BLACK-BOX TEST: RANDOM TESTING for US03 complete_password_reset.
Technique: random testing with the input space constrained.
Random mailboxes, codes, emails, passwords and times are made from small
pools of useful values, with a fixed seed so every run is the same. The
oracle is a set of properties that must hold for every random input."""
import copy
import random
import unittest
from unittest import mock

from jobfinder import accounts, add_minutes

SEED = 2026
RUNS = 3000
NOWS = ["2026-12-14 09:10", "2026-12-14 09:30", "2026-12-14 09:31",
        "2026-12-14 23:59", "2026-12-15 00:10", "2027-01-01 00:00"]
CODES = ["123456", "654321", "000000", "12345", "1234567", "12345a", "",
         "abcdef", " 12345"]
EMAILS = ["sam@example.com", "SAM@EXAMPLE.COM", " sam@example.com ",
          "priya@example.com", "nobody@example.com", ""]
PASSWORDS = ["Maple2026", "Maple2026", "Leicester1", "Ab1", "maple2026",
             "MAPLE2026", "MapleSyrup", "Maple202", "Maple20", "",
             "Axxxxxx1"]


def random_expiry(rng, now):
    return rng.choice([add_minutes(now, -1), now, add_minutes(now, 1),
                       add_minutes(now, 30), add_minutes(now, -600)])


def random_case(rng):
    now = rng.choice(NOWS)
    sam = {"id": "U1", "name": "Sam", "email": "sam@example.com",
           "password": "Leicester1",
           "failed_attempts": rng.choice([0, 1, 3]),
           "locked_until": rng.choice(["", "2026-12-14 09:15"])}
    priya = {"id": "U2", "name": "Priya", "email": "priya@example.com",
             "password": "Leicester1", "failed_attempts": 1,
             "locked_until": ""}
    codes = []
    for number in range(rng.choice([0, 1, 1, 2, 3, 5])):
        codes.append({"id": "C%d" % (number + 1),
                      "code": rng.choice(["123456", "123456", "654321", "000000"]),
                      "email": rng.choice(["sam@example.com",
                                           "priya@example.com"]),
                      "expires": random_expiry(rng, now),
                      "used": rng.random() < 0.25})
    new = rng.choice(PASSWORDS)
    confirm = new if rng.random() < 0.7 else rng.choice(PASSWORDS)
    return (rng.choice(EMAILS), rng.choice(["123456"] * 4 + CODES), new,
            confirm,
            [sam, priya], codes, now, rng.random() < 0.85)


def call(case):
    email, code, new, confirm, accts, codes, now, saves = case
    with mock.patch("jobfinder.accounts.save_record", return_value=saves):
        return accounts.complete_password_reset(
            email, code, new, confirm, accts, codes, now)


def target_of(email, accts):
    """The account the email points at, or None."""
    for account in accts:
        if account["email"] == email.strip().lower():
            return account
    return None


def eligible(case):
    """True when every reset rule is met (constructed valid input)."""
    email, code, new, confirm, accts, codes, now, saves = case
    target = target_of(email, accts)
    matching = [r for r in codes if r["code"] == code]
    if (target is None or len(code) != 6 or not code.isdigit()
            or not matching):
        return False
    record = matching[-1]
    strong = (len(new) >= 8 and any(c.isupper() for c in new)
              and any(c.islower() for c in new)
              and any(c.isdigit() for c in new))
    return (record["email"] == target["email"] and not record["used"]
            and now <= record["expires"] and strong
            and new != target["password"] and new == confirm and saves)


class TestResetRandom(unittest.TestCase):

    def test_properties_hold_for_random_inputs(self):
        rng = random.Random(SEED)
        for _ in range(RUNS):
            case = random_case(rng)
            before_accts = copy.deepcopy(case[4])
            before_codes = copy.deepcopy(case[5])
            message = call(case)
            info = (case, before_accts, before_codes)

            # never crashes, and always gives one of two kinds of message
            self.assertIsInstance(message, str, info)
            self.assertTrue(message.startswith("Password changed")
                            or message.startswith("Error: "), info)

            # only the account the email points at can ever change
            target = target_of(case[0], case[4])
            for now_acct, old_acct in zip(case[4], before_accts):
                if now_acct is not target:
                    self.assertEqual(now_acct, old_acct, info)

            if message.startswith("Password changed"):
                self.assertEqual(target["password"], case[2], info)
                self.assertEqual(target["failed_attempts"], 0, info)
                self.assertEqual(target["locked_until"], "", info)
                self.assertTrue(eligible(
                    (case[0], case[1], case[2], case[3], before_accts,
                     before_codes, case[6], True)), info)
                # exactly one record changed: the newest with this code
                used = [i for i, r in enumerate(case[5]) if r["used"]
                        != before_codes[i]["used"]]
                newest = max(i for i, r in enumerate(before_codes)
                             if r["code"] == case[1])
                self.assertEqual(used, [newest], info)
            else:
                # any error leaves every account and code as it was
                self.assertEqual(case[4], before_accts, info)
                self.assertEqual(case[5], before_codes, info)

    def test_constructed_valid_input_always_succeeds(self):
        rng = random.Random(SEED + 1)
        succeeded = 0
        for _ in range(RUNS * 3):
            case = random_case(rng)
            if not eligible(case):
                continue
            self.assertTrue(call(case).startswith("Password changed"), case)
            succeeded += 1
        self.assertGreater(succeeded, 50)

    def test_a_code_cannot_be_used_twice(self):
        rng = random.Random(SEED + 2)
        checked = 0
        for _ in range(RUNS * 3):
            case = random_case(rng)
            if not eligible(case):
                continue
            self.assertTrue(call(case).startswith("Password changed"))
            # the same details again: the code is now used
            self.assertEqual(
                call(case),
                "Error: that reset code has already been used", case)
            checked += 1
        self.assertGreater(checked, 50)

    def test_failed_save_restores_everything(self):
        rng = random.Random(SEED + 3)
        checked = 0
        for _ in range(RUNS * 3):
            case = list(random_case(rng))
            case[7] = True
            if not eligible(tuple(case)):
                continue
            case[7] = False
            before_accts = copy.deepcopy(case[4])
            before_codes = copy.deepcopy(case[5])
            self.assertEqual(
                call(tuple(case)),
                "Error: the new password could not be saved")
            self.assertEqual(case[4], before_accts)
            self.assertEqual(case[5], before_codes)
            checked += 1
        self.assertGreater(checked, 50)

    def test_a_code_from_the_mailbox_works_for_30_minutes(self):
        rng = random.Random(SEED + 4)
        for _ in range(300):
            now = rng.choice(NOWS)
            sam = {"id": "U1", "name": "Sam", "email": "sam@example.com",
                   "password": "Leicester1", "failed_attempts": 0,
                   "locked_until": ""}
            codes = []
            with mock.patch("jobfinder.accounts.random.randint",
                            side_effect=lambda a, b: rng.randint(a, b)):
                code = accounts.issue_reset_code(
                    "sam@example.com", [sam], codes, now)
            self.assertEqual(len(code), 6)
            self.assertTrue(code.isdigit())
            wait = rng.choice([0, 1, 29, 30, 31, 90])
            later = add_minutes(now, wait)
            with mock.patch("jobfinder.accounts.save_record",
                            return_value=True):
                message = accounts.complete_password_reset(
                    "sam@example.com", code, "Maple2026", "Maple2026",
                    [sam], codes, later)
            if wait <= 30:
                self.assertEqual(message,
                                 "Password changed. You can now sign in")
            else:
                self.assertEqual(
                    message,
                    "Error: that reset code has expired, ask for a new one")


if __name__ == "__main__":
    unittest.main()