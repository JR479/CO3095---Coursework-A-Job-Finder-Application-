"""BLACK-BOX TEST: RANDOM TESTING for US05 update_contact_details.
Technique: random testing with the input space constrained.
Random phones, emails, codes, times and stored data are made from small
pools of useful values, with a fixed seed so every run is the same. The
oracle is a set of properties that must hold for every random input."""
import copy
import random
import unittest
from unittest import mock

from jobfinder import accounts, add_minutes

NOW = "2026-12-14 09:00"
EXPIRES = "2026-12-14 09:30"
LATE = "2026-12-14 09:31"
SAM = "sam@example.com"
PRIYA = "priya@example.com"
NEW = "sam.new@example.com"
CODE = "123456"
BAD_PHONE = "Error: the phone number should be 10 to 15 digits"
BAD_EMAIL = "Error: that does not look like an email address"
TAKEN = "Error: another account already uses that email"
SENT = ("A confirmation code has been sent to sam.new@example.com. Enter "
        "it to finish the change")
EXPIRED = "Error: the confirmation code has expired, please start again"
WRONG = "Error: the confirmation code is not correct"
CHANGED = "Error: your profile was changed after you started editing"
NO_ACCOUNT = "Error: the account for this profile could not be found"
NOT_SAVED = "Error: your contact details could not be saved"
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


SEED = 2026
RUNS = 4000
PHONES = ["07700900999", "+44 7700 900999", "1234567890", "", "12345",
          "07700900abc", "1" * 16]
EMAILS = [SAM, " SAM@example.com", NEW, NEW, NEW, "Sam.New@Example.com",
          PRIYA, "sam", ""]
TIMES = [NOW, "2026-12-14 09:29", EXPIRES, LATE, "2026-12-15 09:00"]


def random_state(rng):
    return make_state(
        waiting_for=rng.choice(["", NEW, NEW, "old.idea@example.com"]),
        revision=rng.choice([4, 4, 4, 4, 3, 5]),
        account_email=rng.choice([SAM] * 6 + ["gone@example.com"]))


def random_inputs(rng):
    return {"phone": rng.choice(PHONES[:3] * 3 + PHONES),
            "postcode": rng.choice(["LE2 1AA", " le2 1aa", ""]),
            "email": rng.choice(EMAILS),
            "code": rng.choice([CODE, CODE, CODE, "654321", ""]),
            "now": rng.choice(TIMES),
            "profile_saves": rng.random() < 0.9,
            "account_saves": rng.random() < 0.9}


class TestContactRandom(unittest.TestCase):

    def test_properties_hold_for_random_inputs(self):
        rng = random.Random(SEED)
        seen = set()
        for _ in range(RUNS):
            state, inputs = random_state(rng), random_inputs(rng)
            before = copy.deepcopy(state)
            message = update(state, **inputs)
            info = (before, inputs, message)
            seen.add(message)
            # the other person's account is never touched
            self.assertEqual(state["accounts"][1], before["accounts"][1],
                             info)
            if message in [UPDATED, EMAIL_UPDATED]:
                new_email = inputs["email"].strip().lower()
                self.assertEqual(state["profile"], {
                    "id": "P1", "email": new_email,
                    "phone": inputs["phone"].strip(),
                    "postcode": inputs["postcode"].strip().upper(),
                    "revision": before["profile"]["revision"] + 1}, info)
                self.assertEqual(state["accounts"][0]["email"], new_email,
                                 info)
                self.assertEqual(state["pending"], {}, info)
            else:
                # nothing is stored until the update succeeds
                self.assertEqual(state["profile"], before["profile"], info)
                self.assertEqual(state["accounts"], before["accounts"],
                                 info)
            if message == EMAIL_UPDATED:
                # the email never changes without the right code in time
                self.assertEqual(before["pending"]["email"], NEW, info)
                self.assertEqual(inputs["code"], CODE, info)
                self.assertLessEqual(inputs["now"], EXPIRES, info)
        # the random inputs reached all eleven possible messages
        self.assertEqual(seen, {BAD_PHONE, BAD_EMAIL, TAKEN, SENT, EXPIRED,
                                WRONG, CHANGED, NO_ACCOUNT, NOT_SAVED,
                                UPDATED, EMAIL_UPDATED})

    def test_random_phone_lengths(self):
        # accepted exactly when there are 10 to 15 digits
        rng = random.Random(SEED + 1)
        for _ in range(1000):
            count = rng.randint(1, 25)
            phone = "".join(rng.choice("0123456789") + rng.choice(["", " "])
                            for _ in range(count))
            phone = rng.choice(["", "+"]) + phone
            expected = UPDATED if 10 <= count <= 15 else BAD_PHONE
            self.assertEqual(update(make_state(), phone=phone), expected,
                             phone)

    def test_random_wait_before_typing_the_code(self):
        # the whole flow: ask for a code, wait, type it
        rng = random.Random(SEED + 2)
        for _ in range(500):
            start = add_minutes(NOW, rng.randint(0, 100000))
            wait = rng.randint(0, 60)
            state = make_state()
            self.assertEqual(update(state, email=NEW, now=start), SENT)
            message = update(state, email=NEW, code=state["pending"]["code"],
                             now=add_minutes(start, wait))
            self.assertEqual(message,
                             EMAIL_UPDATED if wait <= 30 else EXPIRED,
                             (start, wait))

    def test_random_wrong_codes_never_work(self):
        rng = random.Random(SEED + 3)
        for _ in range(500):
            code = str(rng.randint(100000, 999999))
            if code != CODE:
                self.assertEqual(update(make_state(NEW), email=NEW,
                                        code=code), WRONG)

    def test_real_codes_have_six_digits(self):
        for _ in range(200):
            state = make_state()
            accounts.update_contact_details(
                state["profile"], "07700900999", "LE2 1AA", NEW, "", 4,
                state["accounts"], state["pending"], NOW)
            self.assertEqual(len(state["pending"]["code"]), 6)
            self.assertTrue(state["pending"]["code"].isdigit())


if __name__ == "__main__":
    unittest.main()
