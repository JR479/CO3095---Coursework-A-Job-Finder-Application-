"""US14 white-box tests for assess_work_arrangement (research component).

Technique: Concolic Testing
Tool: unittest runs one test per row. See __init__.py for the method.

The job needs three days on site, including Tuesday. Run 2 lists
Thursday twice, leaving just two different days free. Run 3 has
three free days, but none of them is Tuesday.

The symbols match the symbolic execution file. R, G, X, N and W
give the arrangement, remote regions, offices, days on site and
required weekdays. O, g, Y, D and F give the seeker's remote-only
preference, region, places they can reach, limit on days on site
and free weekdays. U counts distinct weekdays in F.

The first job is hybrid, with offices in Derby and Leicester.
It covers the East Midlands and requires 3 days on site, including
Tuesday. The seeker lives in the East Midlands, accepts office work
and can travel to Leicester. They can work on site for 3 days and
are free on Tuesday, Thursday and Friday.

"..." stands for the checks this run shares with run 1.

Run  Change from run 1          Path condition seen          Negated next
1    (none)                     R != "", R != remote, not    N <= U
                                O, R != on-site, G not
                                empty, g != "", g in G, X
                                not empty, X1 not in Y,
                                another office in Y, N <= D,
                                W all in F, N <= U
2    Thursday replaces Friday   ..., N > U                   W all in F
3    Monday replaces Tuesday    ..., Tuesday not in F        N <= D
4    can do 2 days              ..., N > D                   another
                                                             office in Y
5    can travel to Lincoln      ..., no other office in Y    X1 not in Y
6    can travel to Derby        ..., X1 in Y                 X not empty
7    no offices on the advert   ..., X is empty              g in G
8    lives in Scotland          ..., g not in G              g != ""
9    region not given           ..., g = ""                  G not empty
10   no remote regions          ..., G is empty              not O
11   only wants remote work     R != "", R != remote, O      R != remote
12   remote, no office days     R != "", R = remote, ...     R != ""
13   arrangement not given      R = ""                       back to run 1,
                                                             R != on-site
14   on-site role, lives in     R != "", R != remote, not    (nothing left)
     Scotland                   O, R = on-site, ...

Run 14 changes R from hybrid to on-site, reversing R != on-site.
Decisions 3 and 4 now skip the region checks on G and g, so moving
the applicant to Scotland makes no difference.

Expected results by run
  runs 1, 10     Practical, with a note that it is at the Leicester
  and 14         office
  run 2          Not practical, only two different days are listed
  run 3          Not practical, not free on Tuesday
  run 4          Not practical, 3 days are needed and 2 are possible
  run 5          Not practical, no office can be reached
  runs 6 and 12  Practical
  run 7          Unknown, no office is listed
  run 8          Not practical, only open to the East Midlands
  run 9          Unknown, the seeker has to add a region
  run 11         Not practical, the seeker only wants remote work
  run 13         Unknown, the arrangement is not given

Actual results: 14/14 passed.
"""
import unittest

from jobfinder.search import assess_work_arrangement

AT_LEICESTER = ("Practical (at the Leicester office, because Derby is "
                "too far)")


def first_vacancy():
    return {"arrangement": "hybrid", "remote_regions": ["East Midlands"],
            "sites": ["Derby", "Leicester"], "onsite_days": 3,
            "required_weekdays": ["Tuesday"]}


def first_seeker():
    return {"remote_only": False, "region": "East Midlands",
            "locations": ["Leicester"], "onsite_days": 3,
            "weekdays": ["Tuesday", "Thursday", "Friday"]}


class TestAssessWorkArrangementConcolic(unittest.TestCase):

    def test_run_1_first_input(self):
        self.assertEqual(AT_LEICESTER,
                         assess_work_arrangement(first_vacancy(),
                                                 first_seeker()))

    def test_run_2_thursday_repeated(self):
        seeker = first_seeker()
        seeker["weekdays"] = ["Tuesday", "Thursday", "Thursday"]
        self.assertEqual("Not practical: you have not listed enough "
                         "different weekdays",
                         assess_work_arrangement(first_vacancy(), seeker))

    def test_run_3_not_free_on_tuesday(self):
        seeker = first_seeker()
        seeker["weekdays"] = ["Monday", "Thursday", "Friday"]
        self.assertEqual("Not practical: you must be on site on Tuesday "
                         "but you are not free that day",
                         assess_work_arrangement(first_vacancy(), seeker))

    def test_run_4_can_do_two_days(self):
        seeker = first_seeker()
        seeker["onsite_days"] = 2
        self.assertEqual("Not practical: 3 days a week on site are needed "
                         "but you can do 2",
                         assess_work_arrangement(first_vacancy(), seeker))

    def test_run_5_can_travel_to_lincoln(self):
        seeker = first_seeker()
        seeker["locations"] = ["Lincoln"]
        self.assertEqual("Not practical: none of the offices is somewhere "
                         "you can travel to",
                         assess_work_arrangement(first_vacancy(), seeker))

    def test_run_6_can_travel_to_derby(self):
        seeker = first_seeker()
        seeker["locations"] = ["Derby"]
        self.assertEqual("Practical",
                         assess_work_arrangement(first_vacancy(), seeker))

    def test_run_7_no_offices(self):
        vacancy = first_vacancy()
        vacancy["sites"] = []
        self.assertEqual("Unknown: the advert does not list an office",
                         assess_work_arrangement(vacancy, first_seeker()))

    def test_run_8_lives_in_scotland(self):
        seeker = first_seeker()
        seeker["region"] = "Scotland"
        self.assertEqual("Not practical: remote work is only open to "
                         "people in East Midlands",
                         assess_work_arrangement(first_vacancy(), seeker))

    def test_run_9_region_not_given(self):
        seeker = first_seeker()
        seeker["region"] = ""
        self.assertEqual("Unknown: remote work is limited to certain "
                         "regions, so add your region to check",
                         assess_work_arrangement(first_vacancy(), seeker))

    def test_run_10_no_remote_regions(self):
        vacancy = first_vacancy()
        vacancy["remote_regions"] = []
        self.assertEqual(AT_LEICESTER,
                         assess_work_arrangement(vacancy, first_seeker()))

    def test_run_11_only_wants_remote_work(self):
        seeker = first_seeker()
        seeker["remote_only"] = True
        self.assertEqual("Not practical: this role has office days but you "
                         "only want remote work",
                         assess_work_arrangement(first_vacancy(), seeker))

    def test_run_12_remote_role(self):
        vacancy = first_vacancy()
        vacancy["arrangement"] = "remote"
        vacancy["sites"] = []
        vacancy["onsite_days"] = 0
        vacancy["required_weekdays"] = []
        self.assertEqual("Practical",
                         assess_work_arrangement(vacancy, first_seeker()))

    def test_run_13_arrangement_not_given(self):
        vacancy = first_vacancy()
        vacancy["arrangement"] = ""
        self.assertEqual("Unknown: the advert does not say where the work "
                         "is done",
                         assess_work_arrangement(vacancy, first_seeker()))

    def test_run_14_on_site_role(self):
        vacancy = first_vacancy()
        vacancy["arrangement"] = "on-site"
        seeker = first_seeker()
        seeker["region"] = "Scotland"
        self.assertEqual(AT_LEICESTER,
                         assess_work_arrangement(vacancy, seeker))


if __name__ == "__main__":
    unittest.main()
