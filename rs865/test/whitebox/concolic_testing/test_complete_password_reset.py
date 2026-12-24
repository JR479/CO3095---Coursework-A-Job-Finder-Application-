"""WHITE-BOX TESTING: CONCOLIC TESTING for US03 complete_password_reset.

Technique: concolic testing (CONCrete + symbOLIC; research component).
The function is run on REAL values (concrete) while the path condition is
recorded SYMBOLICALLY. To find a new path, one condition from an earlier
run is negated, the new condition list is solved for fresh real values,
and the function is run again on them. Values that are not changed keep
their concrete value from the earlier run. New runs are made from every
run, so the search grows as a tree of runs ("generational search").
"""
import unittest
from unittest import mock

from jobfinder import accounts

NOW = "2026-12-14 09:00"
LATE = "2026-12-14 09:31"
EXPIRES = "2026-12-14 09:30"
SAM = "sam@example.com"
PRIYA = "priya@example.com"
FORMAT = "Error: a reset code is 6 digits"
UNKNOWN = "Error: that reset code is not recognised"
DIFFERENT = "Error: that reset code was sent to a different account"
USED = "Error: that reset code has already been used"
EXPIRED = "Error: that reset code has expired, ask for a new one"
WEAK = ("Error: the password needs 8 characters with a capital, a small "
        "letter and a number")
SAME = "Error: the new password is the same as the old one"
MISMATCH = "Error: the two passwords do not match"
NOT_SAVED = "Error: the new password could not be saved"
OK = "Password changed. You can now sign in"

SEED = {"email": SAM, "code": "123456", "new": "Maple2026",
        "confirm": "Maple2026", "rec_email": SAM, "used": False,
        "now": NOW, "saves": True}


def strong(password):
    return (len(password) >= 8 and any(ch.isupper() for ch in password)
            and any(ch.islower() for ch in password)
            and any(ch.isdigit() for ch in password))


def trace(inputs):
    """The decisions a run goes through, as [(name, value), ...].

    Worked out from the inputs alone (not from the function), in code
    order. A run stops at the first decision that is True.
    """
    path = []
    wrong_length = len(inputs["code"]) != 6
    path.append(("P1a", wrong_length))
    if wrong_length:
        return path
    not_digits = not inputs["code"].isdigit()
    path.append(("P1b", not_digits))
    if not_digits:
        return path
    unknown = inputs["code"] != "123456"          # the mailbox has one code
    path.append(("P2", unknown))
    if unknown:
        return path
    no_account = inputs["email"].strip().lower() != SAM
    path.append(("P3a", no_account))
    if no_account:
        return path
    other = inputs["rec_email"] != SAM
    path.append(("P3b", other))
    if other:
        return path
    path.append(("P4", inputs["used"]))
    if inputs["used"]:
        return path
    expired = inputs["now"] > EXPIRES
    path.append(("P5", expired))
    if expired:
        return path
    weak = not strong(inputs["new"])
    path.append(("P6", weak))
    if weak:
        return path
    same = inputs["new"] == "Leicester1"
    path.append(("P7", same))
    if same:
        return path
    differs = inputs["new"] != inputs["confirm"]
    path.append(("P8", differs))
    if differs:
        return path
    path.append(("P9", not inputs["saves"]))
    return path


def call(inputs):
    account = {"id": "U1", "name": "Sam", "email": SAM,
               "password": "Leicester1", "failed_attempts": 2,
               "locked_until": "2026-12-14 09:15"}
    record = {"id": "C1", "code": "123456", "email": inputs["rec_email"],
              "expires": EXPIRES, "used": inputs["used"]}
    with mock.patch("jobfinder.accounts.save_record",
                    return_value=inputs["saves"]):
        return accounts.complete_password_reset(
            inputs["email"], inputs["code"], inputs["new"],
            inputs["confirm"], [account], [record], inputs["now"])


# run: (negated position in the seed's path, changes to the seed, message)
RUNS = {
    1: (0, {}, OK),
    2: (1, {"code": "12345"}, FORMAT),
    3: (2, {"code": "12345a"}, FORMAT),
    4: (3, {"code": "999999"}, UNKNOWN),
    5: (4, {"email": "nobody@example.com"}, DIFFERENT),
    6: (5, {"rec_email": PRIYA}, DIFFERENT),
    7: (6, {"used": True}, USED),
    8: (7, {"now": LATE}, EXPIRED),
    9: (8, {"new": "maple2026", "confirm": "maple2026"}, WEAK),
    10: (9, {"new": "Leicester1", "confirm": "Leicester1"}, SAME),
    11: (10, {"confirm": "Maple2027"}, MISMATCH),
    12: (11, {"saves": False}, NOT_SAVED),
}

# What the small solver may try: one field changed at a time.
POOLS = {
    "email": ["nobody@example.com"],
    "code": ["12345", "12345a", "999999"],
    "new": ["maple2026", "Leicester1"],
    "confirm": ["Maple2027"],
    "rec_email": [PRIYA],
    "used": [True],
    "now": [LATE],
    "saves": [False],
}


def run_inputs(number):
    inputs = dict(SEED)
    inputs.update(RUNS[number][1])
    return inputs


def solve(parent_path, position):
    """Find inputs that keep the parent's constraints before `position`
    and flip the constraint at `position` (1-based), or None."""
    for field, values in POOLS.items():
        for value in values:
            inputs = dict(SEED)
            inputs[field] = value
            path = trace(inputs)
            if (len(path) >= position
                    and path[:position - 1] == parent_path[:position - 1]
                    and path[position - 1][0] == parent_path[position - 1][0]
                    and path[position - 1][1]
                    != parent_path[position - 1][1]):
                return inputs
    return None


class TestResetConcolic(unittest.TestCase):

    def check_run(self, number):
        negated, _, expected = RUNS[number]
        inputs = run_inputs(number)
        self.assertEqual(call(inputs), expected)

        path = trace(inputs)
        if negated == 0:
            # run 1: the seed, every decision False
            self.assertEqual(len(path), 11)
            self.assertTrue(all(not value for _, value in path))
        else:
            # earlier decisions keep the seed's value, the negated
            # decision flips: a new path
            seed = trace(SEED)
            self.assertEqual(path[:negated - 1], seed[:negated - 1])
            self.assertEqual(path[negated - 1][0], seed[negated - 1][0])
            self.assertEqual(path[negated - 1][1],
                             not seed[negated - 1][1])

    def test_run_01_seed_correct_reset(self):
        self.check_run(1)

    def test_run_02_negate_P1a(self):
        self.check_run(2)

    def test_run_03_negate_P1b(self):
        self.check_run(3)

    def test_run_04_negate_P2(self):
        self.check_run(4)

    def test_run_05_negate_P3a(self):
        self.check_run(5)

    def test_run_06_negate_P3b(self):
        self.check_run(6)

    def test_run_07_negate_P4(self):
        self.check_run(7)

    def test_run_08_negate_P5(self):
        self.check_run(8)

    def test_run_09_negate_P6(self):
        self.check_run(9)

    def test_run_10_negate_P7(self):
        self.check_run(10)

    def test_run_11_negate_P8(self):
        self.check_run(11)

    def test_run_12_negate_P9(self):
        self.check_run(12)

    def test_twelve_runs_reach_twelve_different_paths(self):
        # 12 runs, 12 different paths (the 12 leaves of the symbolic tree)
        paths = {tuple(trace(run_inputs(n))) for n in RUNS}
        self.assertEqual(len(paths), 12)

    def test_solver_finds_a_new_path_for_every_negation(self):
        seed = trace(SEED)
        for position in range(1, 12):
            with self.subTest(negated=seed[position - 1][0]):
                inputs = solve(seed, position)
                self.assertIsNotNone(inputs)
                # the function agrees: a different message from the seed
                self.assertNotEqual(call(inputs), call(SEED))

    def test_no_negation_is_infeasible(self):
        # every constraint of the seed can be flipped on its own
        seed = trace(SEED)
        self.assertEqual(sum(1 for p in range(1, 12)
                             if solve(seed, p) is None), 0)


if __name__ == "__main__":
    unittest.main()