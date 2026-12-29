"""US11 white-box tests for match_vacancy_keywords.

Technique: Branch Testing
Tools: unittest and coverage.py with --branch

A true decision stops the search. In test 9, "administrator" matches the
title, but "databases" separates "Server" and "backups". Test 10 takes
all nine false branches and finds a match.

In test 1, _clean_words drops the punctuation and _split_query ignores
the empty quotes.

Test   Branches taken    Expected result
1      1T                Error: nothing to search for
2      1F 2T             Error: too long
3      1F 2F 3T          Error: quotation mark not closed
4      1F to 3F, 4T      Error: no word after the minus sign
5      1F to 4F, 5T      Error: word both required and excluded
6      1F to 5F, 6T      No match: the vacancy has no text
7      1F to 6F, 7T      No match: excluded term found
8      1F to 7F, 8T      No match: word not found
9      1F to 8F, 9T      No match: phrase not found
10     1F to 9F          Match
(the full messages are in the tests)

Actual results: 10/10 passed.
"""
import unittest

from jobfinder.search import match_vacancy_keywords

VACANCY = {"title": "Database Administrator",
           "organisation": "Foxton Analytics",
           "location": "Nottingham",
           "description": "Look after SQL Server databases, backups and "
                          "access requests."}


class TestMatchVacancyKeywordsBranch(unittest.TestCase):

    def test_1_decision_1_true(self):
        # There is nothing left to look for once the punctuation goes.
        self.assertEqual("Error: type at least one word to search for",
                         match_vacancy_keywords('?! ""', VACANCY))

    def test_2_decision_2_true(self):
        query = "database " * 12          # 108 characters
        self.assertEqual("Error: the search is longer than 100 characters",
                         match_vacancy_keywords(query, VACANCY))

    def test_3_decision_3_true(self):
        self.assertEqual("Error: a quotation mark has not been closed",
                         match_vacancy_keywords('database "sql server',
                                                VACANCY))

    def test_4_decision_4_true(self):
        self.assertEqual("Error: put a word straight after the minus sign",
                         match_vacancy_keywords("- database", VACANCY))

    def test_5_decision_5_true(self):
        # The phrase needs "server", but -server rules it out.
        self.assertEqual("Error: 'server' is both required and excluded",
                         match_vacancy_keywords('"sql server" -server',
                                                VACANCY))

    def test_6_decision_6_true(self):
        self.assertEqual("No match: the vacancy has no text to search",
                         match_vacancy_keywords("database", {}))

    def test_7_decision_7_true(self):
        self.assertEqual("No match: contains the excluded term 'backups'",
                         match_vacancy_keywords("database -backups",
                                                VACANCY))

    def test_8_decision_8_true(self):
        self.assertEqual("No match: the word 'oracle' was not found",
                         match_vacancy_keywords("oracle", VACANCY))

    def test_9_decision_9_true(self):
        self.assertEqual(
            "No match: the phrase 'server backups' was not found",
            match_vacancy_keywords('administrator "server backups"',
                                   VACANCY))

    def test_10_every_decision_false(self):
        self.assertEqual(
            "Match",
            match_vacancy_keywords('administrator "sql server" -oracle',
                                   VACANCY))


if __name__ == "__main__":
    unittest.main()
