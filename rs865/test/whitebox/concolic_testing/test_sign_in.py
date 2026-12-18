"""WHITE-BOX TESTING: CONCOLIC TESTING for US02 sign_in.

Technique: concolic testing (CONCrete + symbOLIC; research component).
The function is run on REAL values (concrete) while the path condition is
recorded SYMBOLICALLY. To find a new path, one condition from an earlier
run is negated, the new condition list is solved for fresh real values,
and the function is run again on them. Values that are not changed keep
their concrete value from the earlier run. New runs are made from every
run, so the search grows as a tree of runs ("generational search").

"""
import unittest

from jobfinder import accounts

NOW = "2026-12-14 09:00"
OLD = "2026-12-14 08:00"          # a lock that has ended
FUTURE = "2026-12-14 09:15"       # a lock still running
SAM = "sam@example.com"
PRIYA = "priya@example.com"
OTHER = ("Error: priya@example.com is signed in on this computer and "
         "must sign out first")
OK = "Signed in as Sam"
UNVERIFIED = "Error: this email address has not been verified yet"
WRONG = "Error: wrong password"


def trace(email, password, account, signed_in, now):
    """The decisions a run goes through, as [(name, value), ...].

    Worked out from the inputs alone (not from sign_in), in code order.
    """
    path = []
    found = email.strip().lower() == account["email"]
    path.append(("P1", not found))
    if not found:
        return path
    path.append(("P2", account["disabled"]))
    if account["disabled"]:
        return path
    locked = account["locked_until"] != "" and now < account["locked_until"]
    path.append(("P3", locked))
    if locked:
        return path
    reset = account["locked_until"] != ""
    count = 0 if reset else account["failed_attempts"]
    path.append(("P4", reset))
    wrong = password != account["password"]
    path.append(("P5", wrong))
    if wrong:
        path.append(("P6", count + 1 >= 3))
        return path
    path.append(("P7", not account["verified"]))
    if not account["verified"]:
        return path
    path.append(("P8", count > 0))
    path.append(("P9", signed_in not in ["", account["email"]]))
    return path


def make_account(changes):
    account = {"id": "U1", "name": "Sam", "email": SAM,
               "password": "Leicester1", "role": "seeker",
               "verified": True, "disabled": False,
               "failed_attempts": 0, "locked_until": ""}
    account.update(changes)
    return account


# run: (parent run, negated position in parent's path, email, password,
#       account changes, signed in, expected message)
RUNS = {
    1: (None, 0, SAM, "Leicester1", {}, "", OK),
    2: (1, 8, SAM, "Leicester1", {}, PRIYA, OTHER),
    3: (1, 7, SAM, "Leicester1", {"failed_attempts": 1}, "", OK),
    4: (1, 6, SAM, "Leicester1", {"verified": False}, "", UNVERIFIED),
    5: (1, 5, SAM, "wrong", {}, "", WRONG),
    6: (1, 4, SAM, "Leicester1", {"locked_until": OLD}, "", OK),
    7: (1, 3, SAM, "Leicester1", {"locked_until": FUTURE}, "",
        "Error: too many wrong passwords, try again after " + FUTURE),
    8: (1, 2, SAM, "Leicester1", {"disabled": True}, "",
        "Error: this account has been disabled"),
    9: (1, 1, "nobody@example.com", "Leicester1", {}, "",
        "Error: there is no account with that email"),
    10: (5, 6, SAM, "wrong", {"failed_attempts": 2}, "",
         "Error: wrong password. The account is locked for 15 minutes"),
    11: (6, 8, SAM, "Leicester1", {"locked_until": OLD}, PRIYA, OTHER),
    12: (6, 6, SAM, "Leicester1",
         {"locked_until": OLD, "verified": False}, "", UNVERIFIED),
    13: (6, 5, SAM, "wrong", {"locked_until": OLD}, "", WRONG),
    14: (3, 8, SAM, "Leicester1", {"failed_attempts": 1}, PRIYA, OTHER),
}


def path_of(run):
    _, _, email, password, changes, signed_in, _ = RUNS[run]
    return trace(email, password, make_account(changes), signed_in, NOW)


class TestSignInConcolic(unittest.TestCase):

    def check_run(self, number):
        parent, negated, email, password, changes, signed_in, expected = \
            RUNS[number]
        account = make_account(changes)
        session = {"email": signed_in, "role": "", "pending": {}}
        message = accounts.sign_in(email, password, [account], session, NOW)
        self.assertEqual(message, expected)

        path = path_of(number)
        if parent is None:
            # run 1: the seed, every decision False
            self.assertTrue(all(not value for _, value in path))
        else:
            # earlier decisions keep the parent's value, the negated
            # decision flips: a new path
            before = path_of(parent)
            self.assertEqual(path[:negated - 1], before[:negated - 1])
            self.assertEqual(path[negated - 1][0], before[negated - 1][0])
            self.assertEqual(path[negated - 1][1], not before[negated - 1][1])

    def test_run_01_seed_correct_sign_in(self):
        self.check_run(1)

    def test_run_02_negate_P9(self):
        self.check_run(2)

    def test_run_03_negate_P8(self):
        self.check_run(3)

    def test_run_04_negate_P7(self):
        self.check_run(4)

    def test_run_05_negate_P5(self):
        self.check_run(5)

    def test_run_06_negate_P4(self):
        self.check_run(6)

    def test_run_07_negate_P3(self):
        self.check_run(7)

    def test_run_08_negate_P2(self):
        self.check_run(8)

    def test_run_09_negate_P1(self):
        self.check_run(9)

    def test_run_10_negate_P6_from_run_5(self):
        self.check_run(10)

    def test_run_11_negate_P9_from_run_6(self):
        self.check_run(11)

    def test_run_12_negate_P7_from_run_6(self):
        self.check_run(12)

    def test_run_13_negate_P5_from_run_6(self):
        self.check_run(13)

    def test_run_14_negate_P9_from_run_3(self):
        self.check_run(14)

    def test_fourteen_runs_reach_every_path(self):
        # 14 runs, 14 different paths (the 14 leaves of the symbolic tree)
        paths = {tuple(path_of(run)) for run in RUNS}
        self.assertEqual(len(paths), 14)

    def test_infeasible_not_P8_after_run_6(self):
        # a lock was cleared, so the count is 0 and "count > 0" is never
        # true, whatever failed_attempts was
        for failed in range(6):
            account = make_account({"locked_until": OLD,
                                    "failed_attempts": failed})
            path = trace(SAM, "Leicester1", account, "", NOW)
            self.assertIn(("P8", False), path)

    def test_infeasible_not_P6_after_run_13(self):
        # a lock was cleared, so 0 + 1 >= 3 is never true
        for failed in range(6):
            account = make_account({"locked_until": OLD,
                                    "failed_attempts": failed})
            path = trace(SAM, "wrong", account, "", NOW)
            self.assertIn(("P6", False), path)


if __name__ == "__main__":
    unittest.main()