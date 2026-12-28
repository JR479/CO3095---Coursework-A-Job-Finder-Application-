"""US10 black-box tests for group_open_vacancies.

Technique: Category Partition Method
Tools: TSLGenerator for the frames, unittest for the tests

TSLgenerator-linux us10_categories.txt -o us10_frames.tsl

Each of the 10 tests uses its frame number and treats 2026-12-14 as
today.

Frame  Expected result
1      left out (draft)
2      left out (closed)
3      left out (the advert has not opened yet)
4      left out (the deadline has passed)
5      shown in "closing soon" with the status "applied"
6      shown in "no deadline"
7      shown in "closing today"
8      shown in "closing soon"
9      shown in "new"
10     shown in "later"
Frames 6 to 10 have the status "not applied".

Actual results: 10/10 passed.
"""
import unittest

from jobfinder.search import group_open_vacancies

TODAY = "2026-12-14"
NOTHING_SHOWN = {"closing today": [], "closing soon": [], "new": [],
                 "later": [], "no deadline": []}


def make_vacancy(status, publish_date, deadline):
    return {"id": "V1", "title": "Data Analyst", "status": status,
            "publish_date": publish_date, "deadline": deadline}


def shown_in(group, deadline, status):
    """Put V1 in the expected group and leave the other four empty."""
    groups = {"closing today": [], "closing soon": [], "new": [],
              "later": [], "no deadline": []}
    groups[group].append({"id": "V1", "title": "Data Analyst",
                          "deadline": deadline, "status": status})
    return groups


class TestGroupOpenVacanciesCategoryPartition(unittest.TestCase):

    def test_frame_1_status_draft(self):
        # Test Case 1 <single>  Status: draft
        vacancy = make_vacancy("draft", "2026-12-01", "2026-12-31")
        self.assertEqual(NOTHING_SHOWN,
                         group_open_vacancies([vacancy], [], TODAY))

    def test_frame_2_status_closed(self):
        # Test Case 2 <single>  Status: closed
        vacancy = make_vacancy("closed", "2026-12-01", "2026-12-31")
        self.assertEqual(NOTHING_SHOWN,
                         group_open_vacancies([vacancy], [], TODAY))

    def test_frame_3_publish_date_after_today(self):
        # Test Case 3 <single>  Publish date: after today
        vacancy = make_vacancy("published", "2026-12-16", "2026-12-31")
        self.assertEqual(NOTHING_SHOWN,
                         group_open_vacancies([vacancy], [], TODAY))

    def test_frame_4_deadline_before_today(self):
        # Test Case 4 <single>  Deadline: before today
        vacancy = make_vacancy("published", "2026-12-01", "2026-12-09")
        self.assertEqual(NOTHING_SHOWN,
                         group_open_vacancies([vacancy], [], TODAY))

    def test_frame_5_applied_yes(self):
        # Test Case 5 <single>  Applied: yes
        vacancy = make_vacancy("published", "2026-12-01", "2026-12-17")
        self.assertEqual(shown_in("closing soon", "2026-12-17", "applied"),
                         group_open_vacancies([vacancy], ["V1"], TODAY))

    def test_frame_6_deadline_blank(self):
        # Test Case 6 (Key = 3.2.1.0.2.)
        vacancy = make_vacancy("published", "2026-12-01", "")
        self.assertEqual(shown_in("no deadline", "", "not applied"),
                         group_open_vacancies([vacancy], [], TODAY))

    def test_frame_7_deadline_today(self):
        # Test Case 7 (Key = 3.2.3.0.2.)
        vacancy = make_vacancy("published", "2026-12-01", "2026-12-14")
        self.assertEqual(shown_in("closing today", "2026-12-14",
                                  "not applied"),
                         group_open_vacancies([vacancy], [], TODAY))

    def test_frame_8_deadline_1_to_7_days_away(self):
        # Test Case 8 (Key = 3.2.4.0.2.)
        vacancy = make_vacancy("published", "2026-12-01", "2026-12-19")
        self.assertEqual(shown_in("closing soon", "2026-12-19",
                                  "not applied"),
                         group_open_vacancies([vacancy], [], TODAY))

    def test_frame_9_far_deadline_and_new_advert(self):
        # Test Case 9 (Key = 3.2.5.1.2.)  Advert age: 3 days or less
        vacancy = make_vacancy("published", "2026-12-13", "2027-01-10")
        self.assertEqual(shown_in("new", "2027-01-10", "not applied"),
                         group_open_vacancies([vacancy], [], TODAY))

    def test_frame_10_far_deadline_and_older_advert(self):
        # Test Case 10 (Key = 3.2.5.2.2.)  Advert age: more than 3 days
        vacancy = make_vacancy("published", "2026-12-01", "2027-01-10")
        self.assertEqual(shown_in("later", "2027-01-10", "not applied"),
                         group_open_vacancies([vacancy], [], TODAY))


if __name__ == "__main__":
    unittest.main()
