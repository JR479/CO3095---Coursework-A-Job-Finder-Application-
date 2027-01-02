"""BLACK-BOX TEST: BOUNDARY VALUE ANALYSIS for US07 save_qualification.
Technique: boundary value analysis. Tests sit just below, on
and just above each edge: the award date against the start date and
today (2026-12-14), the expiry date against the award date, the real
days in a month, the length of a title, and the ids. B = boundary."""
import unittest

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
BAD_EXPIRY = "Error: the expiry date must be a real date (YYYY-MM-DD)"
EXPIRY_FIRST = "Error: the expiry date is before the award date"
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

ONGOING = {"status": "ongoing", "award_date": "", "result": ""}
COPY = {"title": "First Aid", "start_date": "2023-02-27",
        "award_date": "2023-03-01"}       # the same award as U1-Q1


class TestQualificationBoundaries(unittest.TestCase):

    def check_refused(self, message, **changes):
        """The message is right, and the profile was not changed."""
        profile = make_profile()
        self.assertEqual(save(profile, **changes), message)
        self.assertEqual(profile, make_profile())

    def check_added(self, **changes):
        """The qualification is added at the end, the others are kept."""
        profile, item = make_profile(), make_item(**changes)
        self.assertEqual(save(profile, **changes),
                         "Qualification saved: " + item["title"])
        item["id"] = "U1-Q3"
        self.assertEqual(profile["qualifications"],
                         make_profile()["qualifications"] + [item])
        self.assertEqual(profile["revision"], 5)

    # Edge: the award can be on the start date at the earliest
    def test_B1_award_one_day_before_the_start(self):
        self.check_refused(AWARD_FIRST, award_date="2025-01-05")

    def test_B2_award_same_day_as_the_start(self):
        self.check_added(award_date="2025-01-06")

    def test_B3_award_one_day_after_the_start(self):
        self.check_added(award_date="2025-01-07")

    # Edge: the award can be today at the latest
    def test_B4_award_yesterday(self):
        self.check_added(award_date="2026-12-13")

    def test_B5_award_today(self):
        self.check_added(award_date="2026-12-14")

    def test_B6_award_tomorrow(self):
        self.check_refused(FUTURE_AWARD, award_date="2026-12-15")

    def test_B7_start_and_award_both_today(self):
        self.check_added(start_date=TODAY, award_date=TODAY)

    # Edge: the expiry can be on the award date (2025-06-30) at the earliest
    def test_B8_expiry_one_day_before_the_award(self):
        self.check_refused(EXPIRY_FIRST, expiry_date="2025-06-29")

    def test_B9_expiry_same_day_as_the_award(self):
        self.check_added(expiry_date="2025-06-30")

    def test_B10_expiry_one_day_after_the_award(self):
        self.check_added(expiry_date="2025-07-01")

    def test_B11_expiry_very_far_away(self):
        self.check_added(expiry_date="9999-12-31")

    # Edge: the days and months that exist
    def test_B12_first_and_last_day_that_exist(self):
        for date in ["2025-01-01", "2024-12-31", "2024-02-29",
                     "2023-02-28", "2024-04-30"]:
            with self.subTest(date=date):
                self.check_added(start_date=date)

    def test_B13_one_step_outside_the_calendar(self):
        for date in ["2025-01-00", "2024-12-32", "2023-02-29",
                     "2024-04-31", "2025-00-10", "2024-13-10"]:
            with self.subTest(date=date):
                self.check_refused(BAD_START, start_date=date)
                self.check_refused(NO_AWARD, award_date=date)
                self.check_refused(BAD_EXPIRY, expiry_date=date)

    def test_B14_date_one_character_too_short(self):
        self.check_refused(BAD_START, start_date="2025-1-06")
        self.check_refused(NO_AWARD, award_date="2025-6-30")
        self.check_refused(BAD_EXPIRY, expiry_date="2028-6-30")

    # Edge: a title needs at least one character that is not a space
    def test_B15_title_length_0_and_one_space(self):
        self.check_refused(NO_TITLE, title="")
        self.check_refused(NO_TITLE, title=" ")

    def test_B16_title_length_1(self):
        self.check_added(title="A")

    def test_B17_title_very_long(self):
        self.check_added(title="A" * 5000)

    # Edge: an ongoing course has no result, not even one character
    def test_B18_ongoing_result_length_0_and_1(self):
        self.check_added(**dict(ONGOING, result=""))
        self.check_refused(STILL_ONGOING, **dict(ONGOING, result="A"))

    def test_B19_ongoing_result_one_space_counts_as_empty(self):
        self.check_added(**dict(ONGOING, result=" "))

    # Edge: the first and last qualification on the profile
    def test_B20_ids_just_outside_the_list(self):
        self.check_refused(NO_ITEM, id="U1-Q0")
        self.check_refused(NO_ITEM, id="U1-Q3")

    def test_B21_edit_the_first_and_the_last(self):
        for index, item_id in enumerate(["U1-Q1", "U1-Q2"]):
            with self.subTest(item_id=item_id):
                profile = make_profile()
                self.assertEqual(save(profile, id=item_id), SAVED)
                self.assertEqual(profile["qualifications"][index],
                                 make_item(id=item_id))

    # Edge: one small difference means it is not a duplicate
    def test_B22_duplicate_except_for_one_day(self):
        self.check_added(**dict(COPY, award_date="2023-02-28"))
        self.check_added(**dict(COPY, award_date="2023-03-02"))

    def test_B23_duplicate_except_for_one_letter(self):
        self.check_added(**dict(COPY, title="First Ai"))
        self.check_added(**dict(COPY, title="First Aids"))


if __name__ == "__main__":
    unittest.main()
