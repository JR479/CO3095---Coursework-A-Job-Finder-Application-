"""US14 white-box tests for assess_work_arrangement.

Technique: Statement Testing
Tools: unittest and coverage.py for statement coverage

Each test reaches a different return. In tests 6 and 7, the applicant
cannot get to Coventry. In test 7 they can get to Birmingham, so the
function writes the note about the second office before checking the
number of days.

Tests 7 to 10 call available_weekdays. Compare tests 9 and 10. Monday and
Wednesday cover two days, but listing Wednesday twice covers only one.

Expected results:
  test 1  Unknown, the arrangement is not given
  test 2  Not practical, the seeker only wants remote work
  test 3  Unknown, the seeker's region is not given
  test 4  Not practical, the seeker's region is not listed
  test 5  Unknown, no office is listed
  test 6  Not practical, no office can be reached
  test 7  Not practical, 4 days are needed and the seeker can do 2
  test 8  Not practical, the seeker is not free on Wednesday
  test 9  Practical
  test 10 Not practical, only one day is listed twice
(the full messages are in the tests)

Actual results: 10/10 passed.
"""
import unittest

from jobfinder.search import assess_work_arrangement


def vacancy(arrangement, regions, sites, days, weekdays):
    return {"arrangement": arrangement, "remote_regions": regions,
            "sites": sites, "onsite_days": days,
            "required_weekdays": weekdays}


def seeker(remote_only, region, locations, days, weekdays):
    return {"remote_only": remote_only, "region": region,
            "locations": locations, "onsite_days": days,
            "weekdays": weekdays}


class TestAssessWorkArrangementStatement(unittest.TestCase):

    def test_1_arrangement_not_given(self):
        answer = assess_work_arrangement(
            vacancy("", [], ["Coventry"], 2, []),
            seeker(False, "", ["Coventry"], 2, []))
        self.assertEqual("Unknown: the advert does not say where the work "
                         "is done", answer)

    def test_2_seeker_only_wants_remote_work(self):
        answer = assess_work_arrangement(
            vacancy("hybrid", [], ["Coventry"], 2, []),
            seeker(True, "", ["Coventry"], 2, []))
        self.assertEqual("Not practical: this role has office days but you "
                         "only want remote work", answer)

    def test_3_region_not_given(self):
        answer = assess_work_arrangement(
            vacancy("remote", ["Wales"], [], 0, []),
            seeker(False, "", [], 0, []))
        self.assertEqual("Unknown: remote work is limited to certain "
                         "regions, so add your region to check", answer)

    def test_4_region_not_listed(self):
        answer = assess_work_arrangement(
            vacancy("remote", ["Wales"], [], 0, []),
            seeker(False, "Scotland", [], 0, []))
        self.assertEqual("Not practical: remote work is only open to "
                         "people in Wales", answer)

    def test_5_no_office_listed(self):
        answer = assess_work_arrangement(
            vacancy("hybrid", [], [], 2, []),
            seeker(False, "", ["Coventry"], 2, []))
        self.assertEqual("Unknown: the advert does not list an office",
                         answer)

    def test_6_no_office_can_be_reached(self):
        answer = assess_work_arrangement(
            vacancy("hybrid", [], ["Coventry", "Birmingham"], 2, []),
            seeker(False, "", ["Leicester"], 2, []))
        self.assertEqual("Not practical: none of the offices is somewhere "
                         "you can travel to", answer)

    def test_7_too_many_days_at_the_second_office(self):
        answer = assess_work_arrangement(
            vacancy("hybrid", [], ["Coventry", "Birmingham"], 4, []),
            seeker(False, "", ["Birmingham"], 2, []))
        self.assertEqual("Not practical: 4 days a week on site are needed "
                         "but you can do 2", answer)

    def test_8_not_free_on_a_required_day(self):
        answer = assess_work_arrangement(
            vacancy("hybrid", [], ["Coventry"], 2, ["Wednesday"]),
            seeker(False, "", ["Coventry"], 2, ["Monday"]))
        self.assertEqual("Not practical: you must be on site on Wednesday "
                         "but you are not free that day", answer)

    def test_9_practical(self):
        answer = assess_work_arrangement(
            vacancy("hybrid", [], ["Coventry"], 2, ["Wednesday"]),
            seeker(False, "", ["Coventry"], 2, ["Monday", "Wednesday"]))
        self.assertEqual("Practical", answer)

    def test_10_one_day_listed_twice(self):
        answer = assess_work_arrangement(
            vacancy("hybrid", [], ["Coventry"], 2, ["Wednesday"]),
            seeker(False, "", ["Coventry"], 2, ["Wednesday", "Wednesday"]))
        self.assertEqual("Not practical: you have not listed enough "
                         "different weekdays", answer)


if __name__ == "__main__":
    unittest.main()
