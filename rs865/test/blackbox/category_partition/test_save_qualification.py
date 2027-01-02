"""BLACK-BOX TEST: CATEGORY PARTITION for US07 save_qualification.
Technique: category partition. The categories, choices and constraints
are in save_qualification_spec.txt. TSLgenerator turned them into 28
test frames (save_qualification_frames.tsl). Each test below is one
frame, named by its Test Case number. Constraints used: [error],
[single], [property], [if], and [if A && B]."""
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
NO_EXPIRY = "Error: a degree does not expire, so leave the expiry date blank"
BAD_EXPIRY = "Error: the expiry date must be a real date (YYYY-MM-DD)"
EXPIRY_FIRST = "Error: the expiry date is before the award date"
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

ONGOING = {"status": "ongoing", "award_date": "", "result": ""}
COPY = {"title": "First Aid", "start_date": "2023-02-27",
        "award_date": "2023-03-01"}       # the same award as U1-Q1


EXPIRES = {"expiry_date": "2028-06-30"}


class TestQualificationCategoryPartition(unittest.TestCase):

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

    def check_edited(self, **changes):
        """U1-Q1 is replaced where it stands, and nothing is added."""
        profile = make_profile()
        self.assertEqual(save(profile, id="U1-Q1", **changes), SAVED)
        self.assertEqual(profile["qualifications"], [
            make_item(id="U1-Q1", **changes),
            make_profile()["qualifications"][1]])
        self.assertEqual(profile["revision"], 5)

    # Frames 1 to 3: which one, title and start date
    def test_frame_01_id_not_on_the_profile(self):
        self.check_refused(NO_ITEM, id="U1-Q9")

    def test_frame_02_title_blank(self):
        self.check_refused(NO_TITLE, title=" ")

    def test_frame_03_start_not_a_real_date(self):
        self.check_refused(BAD_START, start_date="2025-02-30")

    # Frames 4 to 11: award date and result
    def test_frame_04_award_same_day_as_the_start(self):
        self.check_added(award_date="2025-01-06")

    def test_frame_05_award_today(self):
        self.check_added(award_date=TODAY)

    def test_frame_06_completed_with_no_award_date(self):
        self.check_refused(NO_AWARD, award_date="")

    def test_frame_07_award_before_the_start(self):
        self.check_refused(AWARD_FIRST, award_date="2024-06-30")

    def test_frame_08_award_after_today(self):
        self.check_refused(FUTURE_AWARD, award_date="2027-06-30")

    def test_frame_09_ongoing_with_an_award_date(self):
        self.check_refused(STILL_ONGOING,
                           **dict(ONGOING, award_date="2025-06-30"))

    def test_frame_10_completed_with_no_result(self):
        self.check_added(result="")

    def test_frame_11_ongoing_with_a_result(self):
        self.check_refused(STILL_ONGOING, **dict(ONGOING, result="Pass"))

    # Frames 12 to 16: expiry date
    def test_frame_12_expiry_same_day_as_the_award(self):
        self.check_added(expiry_date="2025-06-30")

    def test_frame_13_expiry_for_a_type_that_cannot_expire(self):
        self.check_refused(NO_EXPIRY, type="degree", **EXPIRES)

    def test_frame_14_expiry_not_a_real_date(self):
        self.check_refused(BAD_EXPIRY, expiry_date="2028-06-31")

    def test_frame_15_expiry_before_the_award(self):
        self.check_refused(EXPIRY_FIRST, expiry_date="2025-03-01")

    def test_frame_16_ongoing_with_an_expiry_date(self):
        self.check_refused(STILL_ONGOING, **ONGOING, **EXPIRES)

    # Frames 17 and 18: duplicates
    def test_frame_17_same_title_and_award_date(self):
        self.check_refused(DUPLICATE, **COPY)

    def test_frame_18_same_title_both_ongoing(self):
        self.check_refused(DUPLICATE, title="data science", **ONGOING)

    # Frames 19 to 23: a new qualification, every choice valid
    def test_frame_19_new_completed_certificate(self):
        self.check_added()

    def test_frame_20_new_certificate_that_expires(self):
        self.check_added(**EXPIRES)

    def test_frame_21_new_completed_degree(self):
        self.check_added(type="degree")

    def test_frame_22_new_ongoing_certificate(self):
        self.check_added(**ONGOING)

    def test_frame_23_new_ongoing_degree(self):
        self.check_added(type="degree", **ONGOING)

    # Frames 24 to 28: the same five choices for an edit
    def test_frame_24_edit_completed_certificate(self):
        self.check_edited()

    def test_frame_25_edit_certificate_that_expires(self):
        self.check_edited(**EXPIRES)

    def test_frame_26_edit_completed_degree(self):
        self.check_edited(type="degree")

    def test_frame_27_edit_ongoing_certificate(self):
        self.check_edited(**ONGOING)

    def test_frame_28_edit_ongoing_degree(self):
        self.check_edited(type="degree", **ONGOING)


if __name__ == "__main__":
    unittest.main()
