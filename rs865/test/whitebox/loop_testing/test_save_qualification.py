"""WHITE-BOX TEST: LOOP TESTING for US07 save_qualification.
Technique: loop testing. Each loop is run with 0, 1, 2, a typical number
and many passes, and left early where it can exit early.
save_qualification has no loop of its own, so the loops tested are in
the helpers it calls:
    Loop 1  for other in qualifications (_is_duplicate_award). Exits
            early at the first duplicate.
    Loop 2  for record in records (find_by_id), looking for the one to
            edit. Exits early on a match.
    Loop 3  the while loop in next_id, looking for an id that is free."""
import unittest

from jobfinder import accounts

TODAY = "2026-12-14"
NO_ITEM = "Error: there is no qualification with that id on your profile"
DUPLICATE = "Error: this qualification is already on your profile"
SAVED = "Qualification saved: Food Hygiene"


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


def make_items(numbers):
    """Qualifications U1-Q1, U1-Q2 ... called T1, T2 ..."""
    return [make_item(id="U1-Q%d" % n, title="T%d" % n) for n in numbers]


def save_to(items, **changes):
    """Save one to these qualifications. Return (message, the list after)."""
    profile = {"id": "U1", "revision": 1, "qualifications": items}
    return save(profile, **changes), profile["qualifications"]


class TestDuplicateLoop(unittest.TestCase):
    """Loop 1: is the new one already on the profile?"""

    def check(self, count, title, expected):
        message, items = save_to(make_items(range(1, count + 1)),
                                 title=title)
        self.assertEqual(message, expected)
        added = 0 if expected == DUPLICATE else 1
        self.assertEqual(len(items), count + added)

    def test_zero_passes(self):
        self.check(0, "T1", "Qualification saved: T1")

    def test_one_pass_no_match(self):
        self.check(1, "T2", "Qualification saved: T2")

    def test_one_pass_match(self):
        self.check(1, "T1", DUPLICATE)

    def test_two_passes_match_on_first_leaves_early(self):
        self.check(2, "T1", DUPLICATE)

    def test_two_passes_match_on_second(self):
        self.check(2, "T2", DUPLICATE)

    def test_typical_passes_match_in_the_middle(self):
        self.check(5, "T3", DUPLICATE)

    def test_many_passes_match_on_last(self):
        self.check(100, "T100", DUPLICATE)

    def test_many_passes_no_match(self):
        self.check(100, "T101", "Qualification saved: T101")


class TestFindLoop(unittest.TestCase):
    """Loop 2: find the one to edit."""

    def check_edited(self, count, number):
        """Only that one is changed, wherever it is in the list."""
        item_id = "U1-Q%d" % number
        message, items = save_to(make_items(range(1, count + 1)),
                                 id=item_id)
        self.assertEqual(message, SAVED)
        expected = make_items(range(1, count + 1))
        expected[number - 1] = make_item(id=item_id)
        self.assertEqual(items, expected)

    def test_zero_passes(self):
        self.assertEqual(save_to([], id="U1-Q1"), (NO_ITEM, []))

    def test_one_pass_match(self):
        self.check_edited(1, 1)

    def test_one_pass_no_match(self):
        self.assertEqual(save_to(make_items([1]), id="U1-Q2"),
                         (NO_ITEM, make_items([1])))

    def test_two_passes_match_on_first_leaves_early(self):
        self.check_edited(2, 1)

    def test_two_passes_match_on_second(self):
        self.check_edited(2, 2)

    def test_typical_passes_match_in_the_middle(self):
        self.check_edited(5, 3)

    def test_many_passes_match_on_last(self):
        self.check_edited(100, 100)

    def test_many_passes_no_match(self):
        self.assertEqual(save_to(make_items(range(1, 101)),
                                 id="U1-Q101")[0], NO_ITEM)


class TestNextIdLoop(unittest.TestCase):
    """Loop 3: count up until an id is free."""

    def check_new_id(self, taken, expected):
        message, items = save_to(make_items(taken))
        self.assertEqual(message, SAVED)
        self.assertEqual(items[-1]["id"], expected)

    def test_zero_passes_the_first_id_is_free(self):
        self.check_new_id([], "U1-Q1")
        self.check_new_id([1, 2], "U1-Q3")

    def test_one_pass(self):
        self.check_new_id([2], "U1-Q3")

    def test_two_passes(self):
        self.check_new_id([3, 4], "U1-Q5")

    def test_typical_passes(self):
        self.check_new_id([6, 7, 8, 9, 10], "U1-Q11")

    def test_many_passes(self):
        self.check_new_id(range(101, 201), "U1-Q201")


if __name__ == "__main__":
    unittest.main()
