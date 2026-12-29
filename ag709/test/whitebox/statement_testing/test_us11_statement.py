"""US11 white-box tests for match_vacancy_keywords.

Technique: Statement Testing
Tools: unittest and coverage.py for statement coverage

One call can reach only one of the ten returns, so each test covers a
different one.

Expected results:
  tests 1 to 5  the "Error" message for each of decisions 1 to 5
  tests 6 to 9  the "No match" message for each of decisions 6 to 9
  test 10       "Match"
(the full messages are in the tests)

Actual results: 10/10 passed.
"""
import unittest

from jobfinder.search import match_vacancy_keywords

VACANCY = {"title": "Graduate Software Tester",
           "organisation": "Foxton Analytics",
           "location": "London",
           "description": "Plan and run manual tests for web applications."}


class TestMatchVacancyKeywordsStatement(unittest.TestCase):

    def test_return_after_decision_1_nothing_to_search_for(self):
        self.assertEqual("Error: type at least one word to search for",
                         match_vacancy_keywords("", VACANCY))

    def test_return_after_decision_2_too_long(self):
        self.assertEqual("Error: the search is longer than 100 characters",
                         match_vacancy_keywords("tester " * 15, VACANCY))

    def test_return_after_decision_3_quote_not_closed(self):
        self.assertEqual("Error: a quotation mark has not been closed",
                         match_vacancy_keywords('"software tester', VACANCY))

    def test_return_after_decision_4_minus_alone(self):
        self.assertEqual("Error: put a word straight after the minus sign",
                         match_vacancy_keywords("tester -", VACANCY))

    def test_return_after_decision_5_conflict(self):
        self.assertEqual("Error: 'tester' is both required and excluded",
                         match_vacancy_keywords("tester -tester", VACANCY))

    def test_return_after_decision_6_no_text(self):
        self.assertEqual("No match: the vacancy has no text to search",
                         match_vacancy_keywords("tester", {"title": ""}))

    def test_return_after_decision_7_excluded_found(self):
        self.assertEqual("No match: contains the excluded term 'london'",
                         match_vacancy_keywords("tester -london", VACANCY))

    def test_return_after_decision_8_word_missing(self):
        self.assertEqual("No match: the word 'automation' was not found",
                         match_vacancy_keywords("tester automation",
                                                VACANCY))

    def test_return_after_decision_9_phrase_missing(self):
        self.assertEqual(
            "No match: the phrase 'manual applications' was not found",
            match_vacancy_keywords('"manual applications"', VACANCY))

    def test_final_return_match(self):
        self.assertEqual("Match",
                         match_vacancy_keywords('tester "manual tests"',
                                                VACANCY))


if __name__ == "__main__":
    unittest.main()
