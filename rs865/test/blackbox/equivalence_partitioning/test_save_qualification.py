"""BLACK-BOX TEST: EQUIVALENCE PARTITIONING for US07 save_qualification.
Technique: equivalence partitioning. Inputs are split into
classes that the function treats the same. One test per class, and only
one input is invalid at a time. V = valid class, I = invalid class."""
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


class TestQualificationValidClasses(unittest.TestCase):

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

    def test_V1_new_completed_qualification(self):
        self.check_added()

    def test_V2_new_ongoing_course(self):
        self.check_added(**ONGOING)

    def test_V3_certificate_with_an_expiry_date(self):
        self.check_added(expiry_date="2028-06-30")

    def test_V4_licence_with_an_expiry_date(self):
        self.check_added(type="licence", expiry_date="2028-06-30")

    def test_V5_types_that_never_expire(self):
        for kind in ["degree", "diploma", "school"]:
            with self.subTest(kind=kind):
                self.check_added(type=kind)

    def test_V6_completed_without_a_result(self):
        self.check_added(result="")

    def test_V7_expiry_date_that_has_already_passed(self):
        self.check_added(expiry_date="2026-06-30")

    def test_V8_edit_a_qualification(self):
        self.check_edited()

    def test_V9_finish_an_ongoing_course(self):
        profile = make_profile()
        self.assertEqual(save(profile, id="U1-Q2", title="Data Science",
                              type="degree"),
                         "Qualification saved: Data Science")
        self.assertEqual(profile["qualifications"][1]["status"],
                         "completed")
        self.assertEqual(len(profile["qualifications"]), 2)

    def test_V10_same_title_awarded_again_later(self):
        self.check_added(title="First Aid")

    def test_V11_edit_keeps_its_own_title_and_award_date(self):
        # a qualification is not a duplicate of itself
        profile = make_profile()
        self.assertEqual(save(profile, id="U1-Q1", **COPY),
                         "Qualification saved: First Aid")
        self.assertEqual(len(profile["qualifications"]), 2)


class TestQualificationInvalidClasses(unittest.TestCase):

    def check_refused(self, message, **changes):
        """The message is right, and the profile was not changed."""
        profile = make_profile()
        self.assertEqual(save(profile, **changes), message)
        self.assertEqual(profile, make_profile())

    def test_I1_id_not_on_the_profile(self):
        self.check_refused(NO_ITEM, id="U1-Q9")

    def test_I2_title_empty(self):
        self.check_refused(NO_TITLE, title="")

    def test_I3_title_only_spaces(self):
        self.check_refused(NO_TITLE, title="   ")

    def test_I4_start_date_empty(self):
        self.check_refused(BAD_START, start_date="")

    def test_I5_start_date_does_not_exist(self):
        self.check_refused(BAD_START, start_date="2025-02-30")

    def test_I6_completed_without_an_award_date(self):
        self.check_refused(NO_AWARD, award_date="")

    def test_I7_award_date_does_not_exist(self):
        self.check_refused(NO_AWARD, award_date="2025-06-31")

    def test_I8_award_before_the_start(self):
        self.check_refused(AWARD_FIRST, award_date="2024-06-30")

    def test_I9_award_in_the_future(self):
        self.check_refused(FUTURE_AWARD, award_date="2027-06-30")

    def test_I10_ongoing_with_a_result(self):
        self.check_refused(STILL_ONGOING, **dict(ONGOING, result="Pass"))

    def test_I11_ongoing_with_an_award_date(self):
        self.check_refused(STILL_ONGOING,
                           **dict(ONGOING, award_date="2025-06-30"))

    def test_I12_ongoing_with_an_expiry_date(self):
        self.check_refused(STILL_ONGOING, expiry_date="2028-06-30",
                           **ONGOING)

    def test_I13_expiry_date_for_a_type_that_never_expires(self):
        for kind in ["degree", "diploma", "school"]:
            with self.subTest(kind=kind):
                self.check_refused(NO_EXPIRY.replace("degree", kind),
                                   type=kind, expiry_date="2028-06-30")

    def test_I14_expiry_date_does_not_exist(self):
        self.check_refused(BAD_EXPIRY, expiry_date="2028-06-31")

    def test_I15_expiry_before_the_award(self):
        self.check_refused(EXPIRY_FIRST, expiry_date="2025-03-01")

    def test_I16_same_title_and_award_date(self):
        self.check_refused(DUPLICATE, **COPY)

    def test_I17_same_ongoing_course_twice(self):
        self.check_refused(DUPLICATE, title="Data Science", **ONGOING)


class TestQualificationWhichMessageWins(unittest.TestCase):
    """Two invalid classes at once: the earlier check answers."""

    def check_refused(self, message, **changes):
        """The message is right, and the profile was not changed."""
        profile = make_profile()
        self.assertEqual(save(profile, **changes), message)
        self.assertEqual(profile, make_profile())

    def test_unknown_id_before_missing_title(self):
        self.check_refused(NO_ITEM, id="U1-Q9", title="")

    def test_missing_title_before_bad_start_date(self):
        self.check_refused(NO_TITLE, title="", start_date="")

    def test_bad_start_date_before_missing_award_date(self):
        self.check_refused(BAD_START, start_date="", award_date="")

    def test_type_cannot_expire_before_expiry_is_not_a_date(self):
        self.check_refused(NO_EXPIRY, type="degree", expiry_date="soon")

    def test_expiry_before_award_before_duplicate(self):
        self.check_refused(EXPIRY_FIRST, expiry_date="2023-01-01", **COPY)


if __name__ == "__main__":
    unittest.main()
