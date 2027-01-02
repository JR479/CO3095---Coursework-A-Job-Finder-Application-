"""BLACK-BOX TEST: RANDOM TESTING for US07 save_qualification.
Technique: random testing with the input space constrained.
Random qualifications are made from small pools of useful values and
from random dates around today, with a fixed seed so every run is the
same. The oracle is a set of properties that must hold for every random
input."""
import random
import re
import unittest
from datetime import date, timedelta

from jobfinder import accounts

TODAY = "2026-12-14"
NO_ITEM = "Error: there is no qualification with that id on your profile"
NO_TITLE = "Error: the qualification needs a title"
BAD_START = "Error: the start date must be a real date (YYYY-MM-DD)"
NO_AWARD = "Error: a completed qualification needs an award date"
AWARD_FIRST = "Error: the award date is before the start date"
FUTURE_AWARD = "Error: the award date is in the future"
STILL_ONGOING = ("Error: a course that is still ongoing cannot have a "
                 "result, an award date or an expiry date yet")
NO_EXPIRY = "Error: a degree does not expire, so leave the expiry date blank"
BAD_EXPIRY = "Error: the expiry date must be a real date (YYYY-MM-DD)"
EXPIRY_FIRST = "Error: the expiry date is before the award date"
DUPLICATE = "Error: this qualification is already on your profile"


def make_profile():
    """One completed qualification (U1-Q1) and one ongoing (U1-Q2)."""
    return {"id": "U1", "revision": 4, "qualifications": [
        {"id": "U1-Q1", "title": "First Aid", "type": "certificate",
         "start_date": "2023-02-27", "status": "completed",
         "award_date": "2023-03-01", "result": "Pass",
         "expiry_date": "2026-03-01"},
        {"id": "U1-Q2", "title": "Data Science", "type": "degree",
         "start_date": "2026-09-28", "status": "ongoing",
         "award_date": "", "result": "", "expiry_date": ""}]}


def make_item(**changes):
    """A valid new completed certificate, with any changes given."""
    item = {"id": "", "title": "Food Hygiene", "type": "certificate",
            "start_date": "2025-01-06", "status": "completed",
            "award_date": "2025-06-30", "result": "Pass",
            "expiry_date": ""}
    item.update(changes)
    return item


def save(profile, **changes):
    return accounts.save_qualification(profile, make_item(**changes), TODAY)

ONGOING = {"status": "ongoing", "award_date": "", "result": ""}


SEED = 2026
RUNS = 6000
IDS = ["", "", "", "U1-Q1", "U1-Q2", "U1-Q9"]
TITLES = ["First Aid", "FIRST AID", "Data Science", "Food Hygiene",
          "Food Hygiene", "Food Hygiene", ""]
TYPES = ["degree", "certificate", "certificate", "licence"]


def random_date(rng, first, last):
    """A date some days from today."""
    day = date.fromisoformat(TODAY) + timedelta(rng.randint(first, last))
    return day.isoformat()


def random_item(rng):
    """Mostly sensible values, with mistakes mixed in."""
    ongoing = rng.random() < 0.4
    award = rng.choice([random_date(rng, -900, 20), random_date(rng, -1, 1),
                        "2023-03-01", "2025-06-31", ""])
    result = rng.choice(["Pass", "2:1", ""])
    expiry = rng.choice(["", "", random_date(rng, -900, 900), award, "soon"])
    if ongoing and rng.random() < 0.8:
        award = result = expiry = ""
    return make_item(
        id=rng.choice(IDS), title=rng.choice(TITLES),
        type=rng.choice(TYPES), status="ongoing" if ongoing else "completed",
        start_date=rng.choice([random_date(rng, -1500, -400)] * 4
                              + ["2023-02-27", "2025-02-30"]),
        award_date=award, result=result, expiry_date=expiry)


def random_valid_item(rng, number):
    """Meets every rule. The number makes the title unique."""
    if rng.random() < 0.4:
        return make_item(title="Course %d" % number, **ONGOING)
    dates = sorted(random_date(rng, -3000, 0) for _ in range(2))
    expiry = rng.choice(["", random_date(rng, 0, 3000)])
    return make_item(title="Course %d" % number, start_date=dates[0],
                     award_date=dates[1], expiry_date=expiry)


class TestQualificationRandom(unittest.TestCase):

    def test_properties_hold_for_random_inputs(self):
        rng = random.Random(SEED)
        seen = set()
        for _ in range(RUNS):
            profile, item = make_profile(), random_item(rng)
            before = dict(item)
            message = accounts.save_qualification(profile, item, TODAY)
            info = (before, message)
            if message.startswith("Error: "):
                # an error never changes the profile
                seen.add(re.sub("degree", "TYPE", message))
                self.assertEqual(profile, make_profile(), info)
                continue
            seen.add("saved")
            self.assertEqual(message,
                             "Qualification saved: " + before["title"])
            # every saved qualification makes sense
            if before["status"] == "ongoing":
                self.assertEqual(before["award_date"] + before["result"]
                                 + before["expiry_date"], "", info)
            else:
                self.assertLessEqual(before["start_date"],
                                     before["award_date"], info)
                self.assertLessEqual(before["award_date"], TODAY, info)
            if before["expiry_date"] != "":
                self.assertIn(before["type"], ["certificate", "licence"])
                self.assertLessEqual(before["award_date"],
                                     before["expiry_date"], info)
            # a new one adds one, an edit does not, and ids stay unique
            items = profile["qualifications"]
            count = 3 if before["id"] == "" else 2
            self.assertEqual(len(items), count, info)
            self.assertEqual(len({i["id"] for i in items}), count, info)
            # no two have the same title and award date
            self.assertEqual(len({(i["title"].lower(), i["award_date"])
                                  for i in items}), count, info)
            self.assertEqual(profile["revision"], 5, info)
        # the random inputs reached all eleven errors and the success
        self.assertEqual(seen, {
            NO_ITEM, NO_TITLE, BAD_START, NO_AWARD, AWARD_FIRST,
            FUTURE_AWARD, STILL_ONGOING, NO_EXPIRY.replace("degree", "TYPE"),
            BAD_EXPIRY, EXPIRY_FIRST, DUPLICATE, "saved"})

    def test_a_valid_one_is_always_saved_and_only_once(self):
        rng = random.Random(SEED + 1)
        for number in range(500):
            profile, item = make_profile(), random_valid_item(rng, number)
            self.assertTrue(accounts.save_qualification(
                profile, dict(item), TODAY).startswith("Qualification"),
                item)
            self.assertEqual(accounts.save_qualification(
                profile, dict(item), TODAY), DUPLICATE, item)

    def test_a_long_random_sequence_of_adds_and_edits(self):
        rng = random.Random(SEED + 2)
        profile = {"id": "U5", "revision": 0, "qualifications": []}
        expected = {}
        for number in range(300):
            item = random_valid_item(rng, number)
            if expected and rng.random() < 0.5:
                item["id"] = rng.choice(sorted(expected))
            self.assertTrue(accounts.save_qualification(
                profile, item, TODAY).startswith("Qualification"))
            expected[item["id"]] = dict(item)
            self.assertEqual(profile["revision"], number + 1)
        self.assertEqual({i["id"]: i for i in profile["qualifications"]},
                         expected)


if __name__ == "__main__":
    unittest.main()
