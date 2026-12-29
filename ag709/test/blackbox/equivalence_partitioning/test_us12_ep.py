"""US12 black-box tests for assess_profile_fit.

Technique: Equivalence Partitioning
Tools: unittest and coverage.py

Today is 2026-12-14. The function returns (result, met, not_met,
incomplete). An "assessed" profile always includes experience. If the
job asks for none, the met list should still contain "experience: N
months (0 needed)".

Class  Input                                       Expected result
EC1    vacancy has no essential criteria           "no essential criteria"
EC2    profile has no skills, courses or jobs      "profile empty"
EC3    required skill is not on the profile        not met
EC4    skill is there but the level is lower       not met
EC5    skill is there at a high enough level       met
EC6    required qualification not on the profile   not met
EC7    qualification is still ongoing              not met
EC8    qualification has expired                   not met
EC9    certificate with no expiry date recorded    incomplete
EC10   qualification is valid                      met
EC11   experience is less than the minimum         not met
EC12   experience is at least the minimum          met
EC13   two jobs at the same time                   months counted once
EC14   expired certificate that has been renewed   met (the newer one
                                                   is used)
EC15   job that starts after today                 not counted
EC16   current job, so it has no end date          counted up to and
                                                   including today
EC17   recorded job ends after today               counted only up to
                                                   and including today
EC18   renewal awarded after today                 earlier certificate
                                                   has expired
EC19   newer award has expired but an older one    met (the older one
       expires today                               is used)
EC20   diploma that does not expire and an         met (the diploma
       expired certificate with the same title     is used)
EC21   expired certificate and a newer renewal     incomplete (the
       with no expiry date recorded                renewal is used)
EC22   certificate whose record has no             incomplete
       expiry_date, or None as its value

One profile covers EC5, EC10 and EC12. It has the required skill,
the right qualification and at least a year of experience. Separate
tests for the other classes keep one failure from hiding another.

Actual results: 20/20 passed.
"""
import unittest

from jobfinder.search import assess_profile_fit

TODAY = "2026-12-14"


def make_vacancy(skills, qualifications, months):
    return {"essential_skills": skills,
            "essential_qualifications": qualifications,
            "min_experience_months": months}


def make_profile(skills, qualifications, jobs):
    return {"skills": skills, "qualifications": qualifications,
            "jobs": jobs}


def skill(name, level):
    return {"name": name, "level": level}


def qualification(title, kind, expiry_date, status="completed"):
    return {"title": title, "type": kind, "status": status,
            "expiry_date": expiry_date}


def job(start_date, end_date):
    return {"start_date": start_date, "end_date": end_date}


class TestAssessProfileFitEP(unittest.TestCase):

    def test_ec1_vacancy_with_no_essential_criteria(self):
        profile = make_profile([skill("SQL", 3)], [], [])
        actual = assess_profile_fit(make_vacancy([], [], 0), profile, TODAY)
        self.assertEqual(("no essential criteria", [], [], []), actual)

    def test_ec2_empty_profile(self):
        vacancy = make_vacancy([skill("SQL", 3)], [], 0)
        actual = assess_profile_fit(vacancy, make_profile([], [], []), TODAY)
        self.assertEqual(("profile empty", [], [], []), actual)

    def test_ec3_skill_not_on_profile(self):
        vacancy = make_vacancy([skill("SQL", 3)], [], 0)
        profile = make_profile([skill("Excel", 4)], [], [])
        actual = assess_profile_fit(vacancy, profile, TODAY)
        self.assertEqual(("assessed", ["experience: 0 months (0 needed)"],
                          ["SQL: not on your profile"], []), actual)

    def test_ec4_skill_level_too_low(self):
        vacancy = make_vacancy([skill("SQL", 4)], [], 0)
        profile = make_profile([skill("SQL", 2)], [], [])
        actual = assess_profile_fit(vacancy, profile, TODAY)
        self.assertEqual(("assessed", ["experience: 0 months (0 needed)"],
                          ["SQL: level 2 but level 4 is needed"], []),
                         actual)

    def test_ec5_ec10_ec12_every_requirement_met(self):
        # The profile has level 5 when 2 is enough, a degree with no expiry
        # date and two years of work when only one is needed.
        vacancy = make_vacancy([skill("SQL", 2)], ["BSc Computer Science"],
                               12)
        profile = make_profile([skill("SQL", 5)],
                               [qualification("BSc Computer Science",
                                              "degree", "")],
                               [job("2024-01-01", "2025-12-31")])
        actual = assess_profile_fit(vacancy, profile, TODAY)
        self.assertEqual(("assessed", ["SQL: level 5", "BSc Computer Science",
                                       "experience: 24 months (12 needed)"],
                          [], []), actual)

    def test_ec6_qualification_not_on_profile(self):
        vacancy = make_vacancy([], ["BSc Computer Science"], 0)
        profile = make_profile([], [qualification("A-level Maths", "school",
                                                  "")], [])
        actual = assess_profile_fit(vacancy, profile, TODAY)
        self.assertEqual(("assessed", ["experience: 0 months (0 needed)"],
                          ["BSc Computer Science: not on your profile"], []),
                         actual)

    def test_ec7_qualification_still_ongoing(self):
        vacancy = make_vacancy([], ["MSc Data Science"], 0)
        profile = make_profile([], [qualification("MSc Data Science",
                                                  "degree", "", "ongoing")],
                               [])
        actual = assess_profile_fit(vacancy, profile, TODAY)
        self.assertEqual(("assessed", ["experience: 0 months (0 needed)"],
                          ["MSc Data Science: course still ongoing"], []),
                         actual)

    def test_ec8_qualification_expired(self):
        vacancy = make_vacancy([], ["First Aid at Work"], 0)
        profile = make_profile([], [qualification("First Aid at Work",
                                                  "certificate",
                                                  "2026-03-01")], [])
        actual = assess_profile_fit(vacancy, profile, TODAY)
        self.assertEqual(("assessed", ["experience: 0 months (0 needed)"],
                          ["First Aid at Work: expired on 2026-03-01"], []),
                         actual)

    def test_ec9_certificate_without_an_expiry_date(self):
        vacancy = make_vacancy([], ["First Aid at Work"], 0)
        profile = make_profile([], [qualification("First Aid at Work",
                                                  "certificate", "")], [])
        actual = assess_profile_fit(vacancy, profile, TODAY)
        self.assertEqual(("assessed", ["experience: 0 months (0 needed)"],
                          [],
                          ["First Aid at Work: expiry date not recorded"]),
                         actual)

    def test_ec11_experience_below_minimum(self):
        # Six months of work falls short of a year.
        vacancy = make_vacancy([], [], 12)
        profile = make_profile([], [], [job("2025-01-01", "2025-06-30")])
        actual = assess_profile_fit(vacancy, profile, TODAY)
        self.assertEqual(("assessed", [],
                          ["experience: 6 months (12 needed)"], []), actual)

    def test_ec13_overlapping_jobs_are_counted_once(self):
        # Count April to June once. The two jobs span nine months.
        vacancy = make_vacancy([], [], 12)
        profile = make_profile([], [], [job("2025-01-01", "2025-06-30"),
                                        job("2025-04-01", "2025-09-30")])
        actual = assess_profile_fit(vacancy, profile, TODAY)
        self.assertEqual(("assessed", [],
                          ["experience: 9 months (12 needed)"], []), actual)

    def test_ec14_renewed_certificate(self):
        # The first certificate expired in March. The renewal was in April.
        old = qualification("First Aid at Work", "certificate", "2026-03-01")
        old["award_date"] = "2023-03-01"
        new = qualification("First Aid at Work", "certificate", "2029-04-10")
        new["award_date"] = "2026-04-10"
        vacancy = make_vacancy([], ["First Aid at Work"], 0)
        expected = ("assessed", ["First Aid at Work",
                                 "experience: 0 months (0 needed)"], [], [])
        profile = make_profile([], [old, new], [])
        self.assertEqual(expected,
                         assess_profile_fit(vacancy, profile, TODAY))
        # Reversing the records should still pick the renewed certificate.
        profile = make_profile([], [new, old], [])
        self.assertEqual(expected,
                         assess_profile_fit(vacancy, profile, TODAY))

    def test_ec15_job_that_has_not_started_yet(self):
        # The January job has yet to start, so it adds no experience.
        vacancy = make_vacancy([], [], 6)
        profile = make_profile([], [], [job("2027-01-04", "")])
        actual = assess_profile_fit(vacancy, profile, TODAY)
        self.assertEqual(("assessed", [],
                          ["experience: 0 months (6 needed)"], []), actual)

    def test_ec16_current_job(self):
        # July to November gives five full months. December is still ongoing.
        vacancy = make_vacancy([], [], 3)
        profile = make_profile([], [], [job("2026-07-01", "")])
        actual = assess_profile_fit(vacancy, profile, TODAY)
        self.assertEqual(("assessed", ["experience: 5 months (3 needed)"],
                          [], []), actual)

    def test_ec17_clock_moved_back_before_job_ended(self):
        vacancy = make_vacancy([], [], 6)
        profile = make_profile([], [], [job("2026-07-01", "2026-12-31")])
        actual = assess_profile_fit(vacancy, profile, TODAY)
        self.assertEqual(("assessed", [],
                          ["experience: 5 months (6 needed)"], []), actual)

    def test_ec18_clock_moved_back_before_renewal(self):
        old = qualification("First Aid at Work", "certificate", "2026-03-01")
        old["award_date"] = "2023-03-01"
        new = qualification("First Aid at Work", "certificate", "2029-03-31")
        new["award_date"] = "2027-01-27"
        vacancy = make_vacancy([], ["First Aid at Work"], 0)
        for awards in [[old, new], [new, old]]:
            profile = make_profile([], awards, [])
            actual = assess_profile_fit(vacancy, profile, TODAY)
            self.assertEqual(["First Aid at Work: expired on 2026-03-01"],
                             actual[2])

    def test_ec19_newer_award_expired_older_one_still_valid(self):
        old = qualification("Food Hygiene", "certificate", TODAY)
        old["award_date"] = "2024-01-10"
        new = qualification("Food Hygiene", "certificate", "2026-06-01")
        new["award_date"] = "2025-06-01"
        vacancy = make_vacancy([], ["Food Hygiene"], 0)
        for awards in [[old, new], [new, old]]:
            profile = make_profile([], awards, [])
            actual = assess_profile_fit(vacancy, profile, TODAY)
            self.assertEqual(("assessed",
                              ["Food Hygiene",
                               "experience: 0 months (0 needed)"],
                              [], []), actual)

    def test_ec20_diploma_and_an_expired_certificate(self):
        diploma = qualification("Food Safety", "diploma", "")
        diploma["award_date"] = "2019-07-01"
        certificate = qualification("Food Safety", "certificate",
                                    "2026-01-10")
        certificate["award_date"] = "2023-01-10"
        vacancy = make_vacancy([], ["Food Safety"], 0)
        for awards in [[diploma, certificate], [certificate, diploma]]:
            profile = make_profile([], awards, [])
            actual = assess_profile_fit(vacancy, profile, TODAY)
            self.assertEqual(("assessed",
                              ["Food Safety",
                               "experience: 0 months (0 needed)"],
                              [], []), actual)

    def test_ec21_renewal_with_no_expiry_date(self):
        old = qualification("First Aid at Work", "certificate",
                            "2026-03-01")
        old["award_date"] = "2023-03-01"
        renewal = qualification("First Aid at Work", "certificate", "")
        renewal["award_date"] = "2026-03-01"
        vacancy = make_vacancy([], ["First Aid at Work"], 0)
        for awards in [[old, renewal], [renewal, old]]:
            profile = make_profile([], awards, [])
            actual = assess_profile_fit(vacancy, profile, TODAY)
            self.assertEqual(("assessed",
                              ["experience: 0 months (0 needed)"], [],
                              ["First Aid at Work: expiry date not "
                               "recorded"]), actual)

    def test_ec22_record_without_an_expiry_date(self):
        award = {"title": "First Aid at Work", "type": "certificate",
                 "status": "completed"}
        vacancy = make_vacancy([], ["First Aid at Work"], 0)
        profile = make_profile([], [award], [])
        expected = ("assessed", ["experience: 0 months (0 needed)"], [],
                    ["First Aid at Work: expiry date not recorded"])
        self.assertEqual(expected,
                         assess_profile_fit(vacancy, profile, TODAY))
        award["expiry_date"] = None
        self.assertEqual(expected,
                         assess_profile_fit(vacancy, profile, TODAY))


if __name__ == "__main__":
    unittest.main()
