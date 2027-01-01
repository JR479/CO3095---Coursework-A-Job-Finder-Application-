"""US14 white-box tests for assess_work_arrangement.

Technique: Loop Testing
Tools: unittest and coverage.py for the coverage report

Loops A to C run inside the helpers used by assess_work_arrangement. The
Loop D tests call available_weekdays directly.

  Loop A  _first_shared(sites[1:], locations)   once for each office
                                                after the first one
  Loop B  _first_not_in(required_weekdays,      once for each required
          weekdays)                             weekday
  Loop C  _in_list(item, items)                 once for each item of
                                                the seeker's list. It
                                                is called inside Loop A
                                                and Loop B, so it is a
                                                nested loop
  Loop D  available_weekdays(days)              once for each entry
                                                including repeats

Derby is too far away. Loop A checks 0, 1, 2 or 4 other offices (m = 4).
Leicester is the only one within reach and comes last whenever it
appears.

A job that needs the applicant on Friday keeps Loop B at one pass. Inside
it, Loop C checks 0, 1, 2 or 5 available days.

To vary Loop B, the applicant stays free Monday to Friday and the job
lists 0, 1, 2 or 5 required days. In the longest list only the fifth day,
Saturday, clashes. The lists have no fixed limit n for the n-1, n and n+1
cases.

Expected results:
  Loop A  skipped: Not practical, no office can be reached.
          1, 2 and 4 passes: Practical, with a note that names the
          last office in the list
  Loop C  0 passes: Not practical, not free on Friday.
          1, 2 and 5 passes: Practical
  Loop B  skipped, 1 and 2 passes: Practical.
          5 passes: Not practical, not free on Saturday (the fifth day)

  Loop D  0, 1, 2 and 5 entries give 0, 1, 1 and 5 different days.
          The two entries are the same day with different capitals.

Actual results: 12/12 passed.
"""
import unittest

from jobfinder.search import assess_work_arrangement, available_weekdays

WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]


def answer_for_offices(sites):
    """Check the offices for someone who can get to Leicester."""
    vacancy = {"arrangement": "hybrid", "sites": sites,
               "remote_regions": [], "onsite_days": 2,
               "required_weekdays": []}
    seeker = {"remote_only": False, "region": "", "onsite_days": 2,
              "locations": ["Leicester"], "weekdays": WEEK}
    return assess_work_arrangement(vacancy, seeker)


def answer_for_days(required_weekdays, free_weekdays):
    """Check whether the applicant is free on each office day."""
    vacancy = {"arrangement": "hybrid", "sites": ["Leicester"],
               "remote_regions": [],
               "onsite_days": max(1, len(required_weekdays)),
               "required_weekdays": required_weekdays}
    seeker = {"remote_only": False, "region": "", "onsite_days": 5,
              "locations": ["Leicester"], "weekdays": free_weekdays}
    return assess_work_arrangement(vacancy, seeker)


class TestAssessWorkArrangementLoop(unittest.TestCase):

    # Loop A: the offices after the first one
    def test_loop_a_skipped(self):
        self.assertEqual("Not practical: none of the offices is somewhere "
                         "you can travel to", answer_for_offices(["Derby"]))

    def test_loop_a_one_pass(self):
        self.assertEqual("Practical (at the Leicester office, because "
                         "Derby is too far)",
                         answer_for_offices(["Derby", "Leicester"]))

    def test_loop_a_two_passes(self):
        self.assertEqual("Practical (at the Leicester office, because "
                         "Derby is too far)",
                         answer_for_offices(["Derby", "Lincoln",
                                             "Leicester"]))

    def test_loop_a_four_passes(self):
        self.assertEqual("Practical (at the Leicester office, because "
                         "Derby is too far)",
                         answer_for_offices(["Derby", "Lincoln", "Coventry",
                                             "Stoke", "Leicester"]))

    # Loop C: the seeker's free days, with one required day
    def test_loop_c_skipped(self):
        self.assertEqual("Not practical: you must be on site on Friday but "
                         "you are not free that day",
                         answer_for_days(["Friday"], []))

    def test_loop_c_one_pass(self):
        self.assertEqual("Practical", answer_for_days(["Friday"],
                                                      ["Friday"]))

    def test_loop_c_two_passes(self):
        self.assertEqual("Practical", answer_for_days(["Friday"],
                                                      ["Monday", "Friday"]))

    def test_loop_c_five_passes_and_loop_b_one_pass(self):
        self.assertEqual("Practical", answer_for_days(["Friday"], WEEK))

    # Loop B checks the required days. The applicant is free on weekdays.
    def test_loop_b_skipped(self):
        self.assertEqual("Practical", answer_for_days([], WEEK))

    def test_loop_b_two_passes(self):
        self.assertEqual("Practical",
                         answer_for_days(["Monday", "Tuesday"], WEEK))

    def test_loop_b_five_passes(self):
        # Missing Saturday would give "Practical" by mistake.
        self.assertEqual("Not practical: you must be on site on Saturday "
                         "but you are not free that day",
                         answer_for_days(WEEK[:4] + ["Saturday"], WEEK))

    def test_loop_d_free_days_including_repeats(self):
        self.assertEqual([], available_weekdays([]))
        self.assertEqual(["Friday"], available_weekdays(["Friday"]))
        self.assertEqual(["Friday"], available_weekdays(["Friday", "friday"]))
        self.assertEqual(WEEK, available_weekdays(WEEK))


if __name__ == "__main__":
    unittest.main()
