"""US14 white-box tests for assess_work_arrangement (research component).

Technique: Symbolic Execution
Tool: unittest checks the examples for the path conditions below.

Symbols
  R = work arrangement, G = regions allowed for remote work
  X = offices, X1 = first office, W = compulsory weekdays
  N = days needed on site. Use the larger of the advertised number
      and the number of different weekdays in W.
  O = whether the applicant wants remote work only
  g = home region, Y = places the applicant can travel to
  D = most days a week the applicant can spend on site
  F = free weekdays, U = number of different days in F, ignoring case

Path  Path condition                              Expected result
P1    R = ""                                      Unknown: arrangement
P2    R is an office role, O is true              Not practical: remote
                                                  only
      (P3 to P12 all start with R = remote, or R is an office role
      and O is false)
P3    R != on-site, G is not empty, g = ""        Unknown: region
P4    R != on-site, G is not empty, g != "",      Not practical: region
      g not in G
      (P5 to P12 all have R = on-site, G empty or g in G, because
      remote regions do not apply to a role with no remote work)
P5    R is an office role, X is empty             Unknown: no office
P6    R is an office role, X1 not in Y,           Not practical: no
      no other office of X in Y                   office near
      (P7 to P9 have N <= D, W all in F and N <= U)
P7    R = remote                                  Practical
P8    office role, X1 in Y                        Practical
P9    office role, X1 not in Y, another office    Practical, with a
      of X in Y                                   note

The last three paths use the office from P8 and change the days.
P10   N > D                                       Not practical: days
P11   N <= D, a day of W is not in F              Not practical: weekday
P12   N <= D, W all in F, N > U                   Not practical: too
                                                  few different days
P12 lists Monday twice. That gives just one free day (U = 1)
when the job needs two.

Actual results: 12/12 passed.
"""
import unittest

from jobfinder.search import assess_work_arrangement


def run_path(arrangement, regions, sites, days_needed, required_days,
             seeker):
    vacancy = {"arrangement": arrangement, "remote_regions": regions,
               "sites": sites, "onsite_days": days_needed,
               "required_weekdays": required_days}
    return assess_work_arrangement(vacancy, seeker)


def make_seeker(remote_only, region, locations, days, weekdays):
    return {"remote_only": remote_only, "region": region,
            "locations": locations, "onsite_days": days,
            "weekdays": weekdays}


class TestAssessWorkArrangementSymbolic(unittest.TestCase):

    def test_p1_arrangement_not_given(self):
        seeker = make_seeker(False, "", ["Leeds"], 2, ["Monday", "Friday"])
        self.assertEqual("Unknown: the advert does not say where the work "
                         "is done",
                         run_path("", [], ["Leeds"], 2, ["Monday"], seeker))

    def test_p2_office_role_and_remote_only(self):
        # R = hybrid, O = true
        seeker = make_seeker(True, "", ["Leeds"], 2, ["Monday"])
        self.assertEqual("Not practical: this role has office days but you "
                         "only want remote work",
                         run_path("hybrid", [], ["Leeds"], 2, ["Monday"],
                                  seeker))

    def test_p3_region_not_given(self):
        # G = [Yorkshire], g = ""
        seeker = make_seeker(False, "", [], 0, [])
        self.assertEqual("Unknown: remote work is limited to certain "
                         "regions, so add your region to check",
                         run_path("remote", ["Yorkshire"], [], 0, [],
                                  seeker))

    def test_p4_region_not_in_the_regions(self):
        # G = [Yorkshire], g = Wales
        seeker = make_seeker(False, "Wales", [], 0, [])
        self.assertEqual("Not practical: remote work is only open to "
                         "people in Yorkshire",
                         run_path("remote", ["Yorkshire"], [], 0, [],
                                  seeker))

    def test_p5_no_office(self):
        # R = hybrid, X = []
        seeker = make_seeker(False, "", ["Leeds"], 2, ["Monday", "Friday"])
        self.assertEqual("Unknown: the advert does not list an office",
                         run_path("hybrid", [], [], 2, ["Monday"], seeker))

    def test_p6_no_office_near(self):
        # X = [York, Hull], Y = [Leeds]
        seeker = make_seeker(False, "", ["Leeds"], 2, ["Monday", "Friday"])
        self.assertEqual("Not practical: none of the offices is somewhere "
                         "you can travel to",
                         run_path("hybrid", [], ["York", "Hull"], 2,
                                  ["Monday"], seeker))

    def test_p7_remote_role(self):
        # R = remote, N = 0, D = 0, W = []
        seeker = make_seeker(True, "", [], 0, [])
        self.assertEqual("Practical",
                         run_path("remote", [], [], 0, [], seeker))

    def test_p8_first_office_near(self):
        # X1 = Leeds, Y = [Leeds], N = D = U = 2, W = [Monday]
        seeker = make_seeker(False, "", ["Leeds"], 2, ["Monday", "Friday"])
        self.assertEqual("Practical",
                         run_path("hybrid", [], ["Leeds"], 2, ["Monday"],
                                  seeker))

    def test_p9_another_office_near(self):
        # X = [York, Leeds], Y = [Leeds]
        seeker = make_seeker(False, "", ["Leeds"], 2, ["Monday", "Friday"])
        self.assertEqual("Practical (at the Leeds office, because York is "
                         "too far)",
                         run_path("hybrid", [], ["York", "Leeds"], 2,
                                  ["Monday"], seeker))

    def test_p10_more_days_than_the_seeker_can_do(self):
        # N = 3, D = 2
        seeker = make_seeker(False, "", ["Leeds"], 2, ["Monday", "Friday"])
        self.assertEqual("Not practical: 3 days a week on site are needed "
                         "but you can do 2",
                         run_path("hybrid", [], ["Leeds"], 3, ["Monday"],
                                  seeker))

    def test_p11_required_day_not_free(self):
        # W = [Monday], F = [Tuesday, Friday]
        seeker = make_seeker(False, "", ["Leeds"], 2, ["Tuesday", "Friday"])
        self.assertEqual("Not practical: you must be on site on Monday but "
                         "you are not free that day",
                         run_path("hybrid", [], ["Leeds"], 2, ["Monday"],
                                  seeker))

    def test_p12_two_days_needed_but_monday_repeated(self):
        # N = D = 2, W = [Monday], U = 1
        seeker = make_seeker(False, "", ["Leeds"], 2, ["Monday", "Monday"])
        self.assertEqual("Not practical: you have not listed enough "
                         "different weekdays",
                         run_path("hybrid", [], ["Leeds"], 2, ["Monday"],
                                  seeker))


if __name__ == "__main__":
    unittest.main()
