"""US11 black-box tests for match_vacancy_keywords.

Technique: Boundary Value Analysis
Tools: unittest and coverage.py

Queries must be 1 to 100 characters long. Test 1 follows the lecture
example and tries both limits and the lengths just inside and outside
them. An empty query is already the shortest possible input. The
middle and high cases use 50 and 150 characters.

Test 1: length of the query
Value             Expected
0 characters      Error (nothing to search for)
1 (a)             searched
2                 searched
50 (middle)       searched
99                searched
100 (b)           searched
101               Error (too long)
150 (high)        Error (too long)

Tests 2 to 6 change one detail at a time. For example, putting one
word between the words of a quoted phrase breaks the match.

Test  Boundary                    Values tested          Expected
2     quotation marks must pair   1, 2 and 3 marks       Error / searched /
                                                         Error
3     phrase words side by side   0 and 1 words between  Match / No match
4     whole words only            "report", "reports",   No match / Match /
                                  "ports"                No match
5     letters after a minus sign  0 and 1                Error / searched
6     words in the vacancy        0 and 1                No match / Match

Actual results: 6/6 passed.
"""
import unittest

from jobfinder.search import match_vacancy_keywords

VACANCY = {"title": "Junior Data Analyst",
           "organisation": "Foxton Analytics",
           "location": "Leicester",
           "description": "Prepare weekly reports using SQL and Excel."}
TOO_LONG = "Error: the search is longer than 100 characters"
NOT_CLOSED = "Error: a quotation mark has not been closed"


class TestMatchVacancyKeywordsBVA(unittest.TestCase):

    def test_1_length_of_the_query(self):
        self.assertEqual("Error: type at least one word to search for",
                         match_vacancy_keywords("", VACANCY))
        # A single letter is valid, but it must match a whole word.
        self.assertEqual("No match: the word 'x' was not found",
                         match_vacancy_keywords("x", VACANCY))
        self.assertEqual("No match: the word 'it' was not found",
                         match_vacancy_keywords("it", VACANCY))
        query = "sql excel " * 5
        self.assertEqual(50, len(query))
        self.assertEqual("Match", match_vacancy_keywords(query, VACANCY))
        query = "sql " * 24 + "sql"
        self.assertEqual(99, len(query))
        self.assertEqual("Match", match_vacancy_keywords(query, VACANCY))
        query = "sql " * 24 + "sql,"
        self.assertEqual(100, len(query))
        self.assertEqual("Match", match_vacancy_keywords(query, VACANCY))
        query = "sql " * 25 + "s"
        self.assertEqual(101, len(query))
        self.assertEqual(TOO_LONG, match_vacancy_keywords(query, VACANCY))
        query = "sql excel " * 15
        self.assertEqual(150, len(query))
        self.assertEqual(TOO_LONG, match_vacancy_keywords(query, VACANCY))

    def test_2_one_two_and_three_quotation_marks(self):
        self.assertEqual(NOT_CLOSED,
                         match_vacancy_keywords('data "analyst', VACANCY))
        self.assertEqual("Match",
                         match_vacancy_keywords('"data" analyst', VACANCY))
        self.assertEqual(NOT_CLOSED,
                         match_vacancy_keywords('"data" "analyst', VACANCY))

    def test_3_phrase_words_together_and_one_word_apart(self):
        self.assertEqual("Match",
                         match_vacancy_keywords('"junior data"', VACANCY))
        self.assertEqual(
            "No match: the phrase 'junior analyst' was not found",
            match_vacancy_keywords('"junior analyst"', VACANCY))

    def test_4_part_of_a_word_and_the_whole_word(self):
        self.assertEqual("No match: the word 'report' was not found",
                         match_vacancy_keywords("report", VACANCY))
        self.assertEqual("Match", match_vacancy_keywords("reports", VACANCY))
        # A search for "ports" should miss "reports".
        self.assertEqual("No match: the word 'ports' was not found",
                         match_vacancy_keywords("ports", VACANCY))

    def test_5_minus_followed_by_0_and_1_letters(self):
        self.assertEqual("Error: put a word straight after the minus sign",
                         match_vacancy_keywords("sql -", VACANCY))
        self.assertEqual("Match", match_vacancy_keywords("sql -x", VACANCY))

    def test_6_vacancy_with_0_and_1_words(self):
        self.assertEqual("No match: the vacancy has no text to search",
                         match_vacancy_keywords("sql", {"title": ""}))
        self.assertEqual("Match",
                         match_vacancy_keywords("sql", {"title": "SQL"}))


if __name__ == "__main__":
    unittest.main()
