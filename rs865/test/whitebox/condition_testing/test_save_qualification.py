"""WHITE-BOX TEST: CONDITION TESTING for US07 save_qualification.
Technique: condition testing. Every condition must be True at least once
and False at least once. Where a decision joins conditions with `and` or
`or`, each part is tested on its own.
Conditions in save_qualification (jobfinder/accounts.py):
    C0a an id was given        C0b none has that id             (and)
    C1  the title is blank
    C2  the start date is not a real date
    C3a it is completed        C3b the award is not a real date (and)
    C4a it is completed        C4b the award is before start    (and)
    C5a it is completed        C5b the award is after today     (and)
    C6a it is not completed    (and, with one of these three:)
        C6b a result   C6c an award date   C6d an expiry date   (or)
    C7a an expiry was given    C7b the type cannot expire       (and)
    C8a an expiry was given    C8b it is not a real date        (and)
    C8c an expiry was given    C8d it is before the award       (and)
    C9  _is_duplicate_award(...)
Conditions in the helper _is_duplicate_award, all joined by `and`:
    D1  another id    D2  same title    D3  same award date
Condition in the helper _store_item:
    S1  existing is None"""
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


class TestQualificationConditions(unittest.TestCase):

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

    # Decision 0: C0a and C0b
    def test_c0a_false_new_s1_true(self):
        self.check_added()

    def test_c0a_true_c0b_false_exists_s1_false(self):
        self.check_edited()

    def test_c0a_true_c0b_true_no_such_id(self):
        self.check_refused(NO_ITEM, id="U1-Q9")

    # C1 and C2 (both False in every test that saves)
    def test_c1_true_no_title(self):
        self.check_refused(NO_TITLE, title=" ")

    def test_c2_true_start_is_not_a_date(self):
        self.check_refused(BAD_START, start_date="soon")

    # Decisions 3 to 5: completed, and the second condition
    def test_c3a_true_c3b_true_no_award_date(self):
        self.check_refused(NO_AWARD, award_date="")

    def test_c4a_true_c4b_true_award_before_start(self):
        self.check_refused(AWARD_FIRST, award_date="2025-01-05")

    def test_c5a_true_c5b_true_award_after_today(self):
        self.check_refused(FUTURE_AWARD, award_date="2026-12-15")

    def test_c3a_c4a_c5a_true_second_conditions_false(self):
        self.check_added(award_date="2025-06-30")

    def test_c3a_c4a_c5a_false_ongoing(self):
        # C6a is True here, and C6b, C6c and C6d are all False
        self.check_added(**ONGOING)

    # Decision 6: C6a and (C6b or C6c or C6d)
    def test_c6a_true_c6b_true_result(self):
        self.check_refused(STILL_ONGOING, **dict(ONGOING, result="Pass"))

    def test_c6a_true_c6b_false_c6c_true_award_date(self):
        self.check_refused(STILL_ONGOING,
                           **dict(ONGOING, award_date="2025-06-30"))

    def test_c6a_true_c6b_c6c_false_c6d_true_expiry(self):
        self.check_refused(STILL_ONGOING, expiry_date="2028-06-30",
                           **ONGOING)

    def test_c6a_false_completed_may_have_all_three(self):
        # C7a, C8a and C8c are True, and C7b, C8b and C8d are False
        self.check_added(result="Pass", award_date="2025-06-30",
                         expiry_date="2028-06-30")

    # Decisions 7 and 8
    def test_c7a_true_c7b_true_type_cannot_expire(self):
        self.check_refused(NO_EXPIRY, type="degree",
                           expiry_date="2028-06-30")

    def test_c7a_false_c7b_true_degree_without_an_expiry(self):
        self.check_added(type="degree")

    def test_c8a_true_c8b_true_expiry_is_not_a_date(self):
        self.check_refused(BAD_EXPIRY, expiry_date="soon")

    def test_c8c_true_c8d_true_expiry_before_award(self):
        self.check_refused(EXPIRY_FIRST, expiry_date="2025-06-29")

    # Decision 9, through the parts of _is_duplicate_award
    def test_c9_true_d1_d2_d3_true(self):
        self.check_refused(DUPLICATE, **COPY)

    def test_c9_false_d1_false_the_same_one(self):
        self.assertEqual(save(make_profile(), id="U1-Q1", **COPY),
                         "Qualification saved: First Aid")

    def test_c9_false_d2_false_other_title(self):
        self.check_added(**dict(COPY, title="Food Hygiene"))

    def test_c9_false_d3_false_other_award_date(self):
        self.check_added(**dict(COPY, award_date="2023-03-02"))


if __name__ == "__main__":
    unittest.main()
