"""BLACK-BOX TEST: RANDOM TESTING for US02 sign_in.
Technique: random testing with the input space constrained.
Random accounts, sessions, times and attempts are made from small pools
of useful values, with a fixed seed so every run is the same. The
oracle is a set of properties that must hold for every random input."""
import copy
import random
import unittest

from jobfinder import accounts, add_minutes

SEED = 2026
RUNS = 3000
CLOCKS = ["2026-12-14 09:00", "2026-12-14 23:50", "2026-12-31 23:55",
          "2027-02-28 23:59", "2028-02-28 23:45", "2026-12-14 00:00"]
EMAILS = ["sam@example.com", "SAM@EXAMPLE.COM", " sam@example.com ",
          "priya@example.com", "nobody@example.com", "", "   "]
PASSWORDS = ["Leicester1", "leicester1", "Leicester1 ", "", "wrong",
             "Leicester"]
SIGNED_IN = [None, "", "sam@example.com", "priya@example.com", "other@x.com"]
LOCKS = ["before", "equal", "after", "none"]


def pick_lock(rng, now):
    """Return a locked_until value in the chosen place relative to now."""
    kind = rng.choice(LOCKS)
    if kind == "none":
        return ""
    if kind == "equal":
        return now
    if kind == "before":
        return add_minutes(now, -rng.choice([1, 15, 600]))
    return add_minutes(now, rng.choice([1, 14, 15, 600]))


def random_case(rng):
    now = rng.choice(CLOCKS)
    sam = {"id": "U1", "name": "Sam", "email": "sam@example.com",
           "password": "Leicester1", "role": "seeker",
           "verified": rng.random() < 0.8, "disabled": rng.random() < 0.15,
           "failed_attempts": rng.choice([0, 0, 1, 2, 3, 4]),
           "locked_until": pick_lock(rng, now)}
    priya = {"id": "U2", "name": "Priya", "email": "priya@example.com",
             "password": "Leicester1", "role": "seeker", "verified": True,
             "disabled": False, "failed_attempts": 1, "locked_until": ""}
    signed_in = rng.choice(SIGNED_IN)
    session = {"role": "", "pending": {}}
    if signed_in is not None:
        session["email"] = signed_in
    return (rng.choice(EMAILS), rng.choice(PASSWORDS), [sam, priya],
            session, now)


def eligible(account, password, session, now):
    """True when every sign in rule is met (constructed valid input)."""
    locked = account["locked_until"] != "" and now < account["locked_until"]
    return (not account["disabled"] and not locked and account["verified"]
            and password == account["password"]
            and session.get("email", "") in ["", account["email"]])


def target_of(email, accts):
    """The account the email points at, or None."""
    for account in accts:
        if account["email"] == email.strip().lower():
            return account
    return None


class TestSignInRandom(unittest.TestCase):

    def test_properties_hold_for_random_inputs(self):
        rng = random.Random(SEED)
        for _ in range(RUNS):
            email, password, accts, session, now = random_case(rng)
            before_accts = copy.deepcopy(accts)
            before_session = copy.deepcopy(session)
            message = accounts.sign_in(email, password, accts, session, now)
            info = (email, password, before_accts, before_session, now)

            # never crashes and always gives one of two kinds of message
            self.assertIsInstance(message, str, info)
            self.assertTrue(message.startswith("Signed in as ")
                            or message.startswith("Error: "), info)

            # an account the email does not point at is never changed
            target = target_of(email, accts)
            for now_acct, old_acct in zip(accts, before_accts):
                if now_acct is not target:
                    self.assertEqual(now_acct, old_acct, info)

            if message.startswith("Signed in as "):
                # success only for a right, allowed sign in
                self.assertIsNotNone(target, info)
                self.assertEqual(session["email"], target["email"], info)
                self.assertEqual(target["failed_attempts"], 0, info)
                self.assertEqual(target["locked_until"], "", info)
                self.assertFalse(target["disabled"], info)
                self.assertTrue(target["verified"], info)
                self.assertEqual(password, target["password"], info)
            else:
                # a failed sign in never signs anyone in
                self.assertEqual(session.get("email"),
                                 before_session.get("email"), info)
                self.assertEqual(session.get("role"),
                                 before_session.get("role"), info)

    def test_unknown_disabled_or_locked_change_nothing(self):
        rng = random.Random(SEED + 1)
        checked = 0
        for _ in range(RUNS):
            email, password, accts, session, now = random_case(rng)
            target = target_of(email, accts)
            locked = (target is not None and target["locked_until"] != ""
                      and now < target["locked_until"])
            if target is not None and not target["disabled"] and not locked:
                continue
            before = copy.deepcopy(accts)
            accounts.sign_in(email, password, accts, session, now)
            self.assertEqual(accts, before, (email, password, now))
            checked += 1
        self.assertGreater(checked, 100)

    def test_wrong_password_counts_and_locks(self):
        rng = random.Random(SEED + 2)
        seen_lock = seen_count = 0
        for _ in range(RUNS):
            _, _, accts, session, now = random_case(rng)
            sam = accts[0]
            sam["disabled"] = False
            locked = (sam["locked_until"] != ""
                      and now < sam["locked_until"])
            if locked:
                continue
            # a lock that has ended starts the count again from zero
            start = 0 if sam["locked_until"] != "" else sam["failed_attempts"]
            message = accounts.sign_in("sam@example.com", "wrong", accts,
                                       session, now)
            self.assertEqual(sam["failed_attempts"], start + 1, now)
            if start + 1 >= 3:
                seen_lock += 1
                self.assertEqual(sam["locked_until"], add_minutes(now, 15))
                self.assertIn("locked for 15 minutes", message)
            else:
                seen_count += 1
                self.assertEqual(sam["locked_until"], "")
                self.assertEqual(message, "Error: wrong password")
        self.assertGreater(seen_lock, 100)
        self.assertGreater(seen_count, 100)

    def test_constructed_valid_input_always_signs_in(self):
        rng = random.Random(SEED + 3)
        signed_in = 0
        for _ in range(RUNS):
            email, _, accts, session, now = random_case(rng)
            sam = accts[0]
            if email.strip().lower() != "sam@example.com":
                continue
            if not eligible(sam, "Leicester1", session, now):
                continue
            message = accounts.sign_in(email, "Leicester1", accts, session,
                                       now)
            self.assertEqual(message, "Signed in as Sam", (email, now))
            signed_in += 1
        self.assertGreater(signed_in, 50)

    def test_random_attempts_in_a_row_follow_the_lockout_rule(self):
        rng = random.Random(SEED + 4)
        for _ in range(200):
            sam = {"id": "U1", "name": "Sam", "email": "sam@example.com",
                   "password": "Leicester1", "role": "seeker",
                   "verified": True, "disabled": False,
                   "failed_attempts": 0, "locked_until": ""}
            session = {"email": "", "role": "", "pending": {}}
            now = "2026-12-14 09:00"
            for _ in range(12):
                now = add_minutes(now, rng.choice([0, 1, 5, 14, 15, 16]))
                locked_before = (sam["locked_until"] != ""
                                 and now < sam["locked_until"])
                right = rng.random() < 0.4
                message = accounts.sign_in(
                    "sam@example.com", "Leicester1" if right else "wrong",
                    [sam], session, now)
                if locked_before:
                    # even the right password is refused while locked
                    self.assertTrue(message.startswith(
                        "Error: too many wrong passwords"), message)
                elif right:
                    self.assertEqual(message, "Signed in as Sam")
                    session["email"] = ""
                else:
                    self.assertLessEqual(sam["failed_attempts"], 3)
                    self.assertEqual(sam["failed_attempts"] == 3,
                                     sam["locked_until"] != "")


if __name__ == "__main__":
    unittest.main()