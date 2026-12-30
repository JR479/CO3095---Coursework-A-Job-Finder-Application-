"""WHITE-BOX TEST: LOOP TESTING for US05 update_contact_details.
Technique: loop testing. Each loop is run with 0, 1, 2, a typical number
and many passes, and left early where it can exit early.
update_contact_details has no loop of its own, so the loops tested are
in the helpers it calls:
    Loop 1  for account in accounts (find_account), looking for someone
            who already uses the new email. Exits early on a match.
    Loop 2  the same loop, looking for the profile's own account.
    Loop 3  for index in range(len(records)) (save_record). Never exits
            early."""
import unittest
from unittest import mock

from jobfinder import accounts

NOW = "2026-12-14 09:00"
EXPIRES = "2026-12-14 09:30"
SAM = "sam@example.com"
PRIYA = "priya@example.com"
NEW = "sam.new@example.com"
CODE = "123456"
TAKEN = "Error: another account already uses that email"
SENT = ("A confirmation code has been sent to sam.new@example.com. Enter "
        "it to finish the change")
NO_ACCOUNT = "Error: the account for this profile could not be found"
UPDATED = "Contact details updated"
EMAIL_UPDATED = "Contact details and sign-in email updated"


def make_state(waiting_for="", revision=4, account_email=SAM):
    """The stored data. waiting_for = email a code was already sent to."""
    pending = {}
    if waiting_for != "":
        pending = {"email": waiting_for, "code": CODE, "expires": EXPIRES}
    return {"profile": {"id": "P1", "email": SAM, "phone": "07700900123",
                        "postcode": "LE1 7RH", "revision": revision},
            "accounts": [{"id": "U1", "email": account_email},
                         {"id": "U2", "email": PRIYA}],
            "pending": pending}


def update(state, phone="07700900999", postcode="LE2 1AA", email=SAM,
           code="", now=NOW, profile_saves=True, account_saves=True):
    """Call the function without writing to the real data file.

    Editing always began at revision 4, and a new code is always 123456.
    """
    works = {"profiles": profile_saves, "accounts": account_saves}
    with mock.patch("jobfinder.accounts.save_record",
                    side_effect=lambda name, record: works[name]), \
            mock.patch("jobfinder.accounts.random.randint",
                       return_value=int(CODE)):
        return accounts.update_contact_details(
            state["profile"], phone, postcode, email, code, 4,
            state["accounts"], state["pending"], now)


def others(count):
    """Accounts p1@x.com ... pN@x.com, none of them Sam's."""
    return [{"id": "X%d" % n, "email": "p%d@x.com" % n}
            for n in range(1, count + 1)]


class TestNewEmailLoop(unittest.TestCase):
    """Loop 1: is the new email used by another account?"""

    def ask_for(self, email, count):
        state = make_state()
        state["accounts"] = others(count)
        return update(state, email=email)

    def test_zero_passes(self):
        self.assertEqual(self.ask_for(NEW, 0), SENT)

    def test_one_pass_no_match(self):
        self.assertEqual(self.ask_for(NEW, 1), SENT)

    def test_one_pass_match(self):
        self.assertEqual(self.ask_for("p1@x.com", 1), TAKEN)

    def test_two_passes_match_on_first_leaves_early(self):
        self.assertEqual(self.ask_for("p1@x.com", 2), TAKEN)

    def test_two_passes_match_on_second(self):
        self.assertEqual(self.ask_for("p2@x.com", 2), TAKEN)

    def test_typical_passes_match_in_the_middle(self):
        self.assertEqual(self.ask_for("p3@x.com", 5), TAKEN)

    def test_many_passes_match_on_last(self):
        self.assertEqual(self.ask_for("p100@x.com", 100), TAKEN)

    def test_many_passes_no_match(self):
        self.assertEqual(self.ask_for(NEW, 100), SENT)


class TestOwnAccountLoop(unittest.TestCase):
    """Loop 2: find the account that belongs to the profile."""

    def check_found(self, before, after):
        """Only Sam's account gets the new email, wherever it is."""
        state = make_state(NEW)
        state["accounts"] = (others(before) + [{"id": "U1", "email": SAM}]
                             + others(after))
        self.assertEqual(update(state, email=NEW, code=CODE), EMAIL_UPDATED)
        self.assertEqual(state["accounts"],
                         others(before) + [{"id": "U1", "email": NEW}]
                         + others(after))

    def check_missing(self, count):
        state = make_state()
        state["accounts"] = others(count)
        self.assertEqual(update(state), NO_ACCOUNT)

    def test_zero_passes(self):
        self.check_missing(0)

    def test_one_pass_match(self):
        self.check_found(0, 0)

    def test_one_pass_no_match(self):
        self.check_missing(1)

    def test_two_passes_match_on_first_leaves_early(self):
        self.check_found(0, 1)

    def test_two_passes_match_on_second(self):
        self.check_found(1, 0)

    def test_typical_passes_match_in_the_middle(self):
        self.check_found(2, 2)

    def test_many_passes_match_on_last(self):
        self.check_found(99, 0)

    def test_many_passes_no_match(self):
        self.check_missing(100)


class TestSaveRecordLoop(unittest.TestCase):
    """Loop 3: replace the saved profile and account in the data file."""

    def check_written(self, before, after):
        """Both records are replaced where they stood in a fake file."""
        state = make_state()
        file = {"profiles": others(before) + [{"id": "P1"}] + others(after),
                "accounts": others(before) + [{"id": "U1"}] + others(after)}
        with mock.patch("jobfinder.load_data", return_value=file), \
                mock.patch("jobfinder.save_data", return_value=True):
            message = accounts.update_contact_details(
                state["profile"], "07700900999", "LE2 1AA", SAM, "", 4,
                state["accounts"], state["pending"], NOW)
        self.assertEqual(message, UPDATED)
        for name, record in [("profiles", state["profile"]),
                             ("accounts", state["accounts"][0])]:
            self.assertEqual(file[name],
                             others(before) + [record] + others(after))

    def test_zero_passes_records_are_added(self):
        state, file = make_state(), {}
        with mock.patch("jobfinder.load_data", return_value=file), \
                mock.patch("jobfinder.save_data", return_value=True):
            accounts.update_contact_details(
                state["profile"], "07700900999", "LE2 1AA", SAM, "", 4,
                state["accounts"], state["pending"], NOW)
        self.assertEqual(file, {"profiles": [state["profile"]],
                                "accounts": [state["accounts"][0]]})

    def test_one_pass(self):
        self.check_written(0, 0)

    def test_two_passes_match_on_first(self):
        self.check_written(0, 1)

    def test_two_passes_match_on_second(self):
        self.check_written(1, 0)

    def test_typical_passes_match_in_the_middle(self):
        self.check_written(2, 2)

    def test_many_passes_match_on_last(self):
        self.check_written(99, 0)


if __name__ == "__main__":
    unittest.main()
