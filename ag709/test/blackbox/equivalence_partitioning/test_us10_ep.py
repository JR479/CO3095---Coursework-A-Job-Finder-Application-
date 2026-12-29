"""US10 black-box tests for group_open_vacancies.

Technique: Equivalence Partitioning
Tools: unittest and coverage.py

Each class uses one example. The date is fixed at 2026-12-14.

Class  Input                                    Expected result
EC1    status is draft                          vacancy left out
EC2    status is closed                         vacancy left out
EC3    publish date is after today              vacancy left out
EC4    deadline is before today                 vacancy left out
EC5    deadline is blank                        "no deadline" group
EC6    deadline is not a real date              "no deadline" group
EC7    deadline is today                        "closing today" group
EC8    deadline is 1 to 7 days away             "closing soon" group
EC9    deadline further away, advert is new     "new" group
EC10   deadline further away, advert is older   "later" group
EC11   vacancy id is in applied_ids             status "applied"
EC12   vacancy id is not in applied_ids         status "not applied"
EC13   status is unrecognised                   vacancy left out
EC14   publication date is invalid              vacancy left out
EC15   publication date is missing              vacancy left out

EC1 to EC4 and EC13 to EC15 each hide a vacancy for a different
reason, so each has its own test. EC6 checks what happens with a bad
deadline. An invalid deadline leaves the job visible. An invalid
publication date hides it.

One list covers all five groups (EC5 and EC7 to EC10). Another pairs
a vacancy the user has applied for (EC11) with one they haven't
applied for (EC12).

Actual results: 10/10 passed.
"""
import unittest

from jobfinder.search import group_open_vacancies

TODAY = "2026-12-14"


def make_vacancy(status, publish_date, deadline, vacancy_id="V1"):
    """Build a vacancy with only the fields that US10 reads."""
    return {"id": vacancy_id, "title": "Data Analyst", "status": status,
            "publish_date": publish_date, "deadline": deadline}


def shown(vacancy_id, deadline, status):
    """How a vacancy appears in its group."""
    return {"id": vacancy_id, "title": "Data Analyst", "deadline": deadline,
            "status": status}


def expected_groups(group, deadline, status):
    """Put V1 in the expected group. Use "" to leave all groups empty."""
    groups = {"closing today": [], "closing soon": [], "new": [],
              "later": [], "no deadline": []}
    if group != "":
        groups[group].append(shown("V1", deadline, status))
    return groups


class TestGroupOpenVacanciesEP(unittest.TestCase):

    def test_ec1_draft_is_left_out(self):
        vacancy = make_vacancy("draft", "2026-12-01", "2026-12-31")
        actual = group_open_vacancies([vacancy], [], TODAY)
        self.assertEqual(expected_groups("", "", ""), actual)

    def test_ec2_closed_is_left_out(self):
        vacancy = make_vacancy("closed", "2026-12-01", "2026-12-31")
        actual = group_open_vacancies([vacancy], [], TODAY)
        self.assertEqual(expected_groups("", "", ""), actual)

    def test_ec3_not_yet_advertised_is_left_out(self):
        vacancy = make_vacancy("published", "2026-12-20", "2027-01-20")
        actual = group_open_vacancies([vacancy], [], TODAY)
        self.assertEqual(expected_groups("", "", ""), actual)

    def test_ec4_passed_deadline_is_left_out(self):
        vacancy = make_vacancy("published", "2026-11-01", "2026-12-05")
        actual = group_open_vacancies([vacancy], [], TODAY)
        self.assertEqual(expected_groups("", "", ""), actual)

    def test_ec6_deadline_that_is_not_a_date(self):
        vacancy = make_vacancy("published", "2026-10-01", "end of term")
        actual = group_open_vacancies([vacancy], [], TODAY)
        self.assertEqual(expected_groups("no deadline", "end of term",
                                         "not applied"), actual)

    def test_ec5_and_ec7_to_ec10_one_vacancy_for_each_group(self):
        vacancies = [
            make_vacancy("published", "2026-10-01", "", "V1"),
            make_vacancy("published", "2026-11-20", "2026-12-14", "V2"),
            make_vacancy("published", "2026-12-01", "2026-12-18", "V3"),
            # A two-day-old advert with about a month left to apply.
            make_vacancy("published", "2026-12-12", "2027-01-15", "V4"),
            # This advert is too old for "new" and has about seven weeks left.
            make_vacancy("published", "2026-11-01", "2027-01-31", "V5")]
        actual = group_open_vacancies(vacancies, [], TODAY)
        self.assertEqual(
            {"closing today": [shown("V2", "2026-12-14", "not applied")],
             "closing soon": [shown("V3", "2026-12-18", "not applied")],
             "new": [shown("V4", "2027-01-15", "not applied")],
             "later": [shown("V5", "2027-01-31", "not applied")],
             "no deadline": [shown("V1", "", "not applied")]}, actual)

    def test_ec11_and_ec12_applied_and_not_applied(self):
        vacancies = [make_vacancy("published", "2026-12-01", "2026-12-18",
                                  "V1"),
                     make_vacancy("published", "2026-12-01", "2026-12-18",
                                  "V2")]
        actual = group_open_vacancies(vacancies, ["V7", "V1"], TODAY)
        self.assertEqual([shown("V1", "2026-12-18", "applied"),
                          shown("V2", "2026-12-18", "not applied")],
                         actual["closing soon"])

    def test_ec13_unknown_status(self):
        vacancy = make_vacancy("cancelled", "2026-12-01", "2026-12-31")
        actual = group_open_vacancies([vacancy], [], TODAY)
        self.assertEqual(expected_groups("", "", ""), actual)

    def test_ec14_invalid_publication_date(self):
        vacancy = make_vacancy("published", "2026-02-30", "2026-12-31")
        actual = group_open_vacancies([vacancy], [], TODAY)
        self.assertEqual(expected_groups("", "", ""), actual)

    def test_ec15_missing_publication_date(self):
        vacancy = {"id": "V1", "title": "Data Analyst",
                   "status": "published", "deadline": "2026-12-18"}
        actual = group_open_vacancies([vacancy], [], TODAY)
        self.assertEqual(expected_groups("", "", ""), actual)


if __name__ == "__main__":
    unittest.main()
