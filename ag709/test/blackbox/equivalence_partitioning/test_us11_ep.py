"""US11 black-box tests for match_vacancy_keywords.

Technique: Equivalence Partitioning
Tools: unittest and coverage.py

Each class uses one example query. Only EC12, EC15 and EC16 change the
advert, so the other searches all use the same text.

Class  Query                                      Expected result
EC1    blank                                      Error (nothing to find)
EC2    longer than 100 characters                 Error (too long)
EC3    a quotation mark left open                 Error (quote not closed)
EC4    a minus sign with no word after it         Error (no term)
EC5    the same word required and excluded        Error (conflict)
EC6    one word that is in the vacancy            Match
EC7    one word that is not in the vacancy        No match (word)
EC8    quoted phrase that is in the vacancy       Match
EC9    quoted words that are not side by side     No match (phrase)
EC10   excluded word that is not in the vacancy   Match
EC11   excluded word that is in the vacancy       No match (excluded)
EC12   any query, vacancy with no text            No match (no text)
EC13   word typed in capitals with punctuation    Match
EC14   quoted words that are side by side but in  No match (phrase)
       two different fields
EC15   word that is in quotation marks in the     Match
       vacancy
EC16   the word none, vacancy with a field that   No match (word)
       has no value (None)

The search stops at the first failed check, so each error and each "No
match" case has its own test. A single query covers EC6, EC8, EC10 and
EC13 together. In 'REPORTS! "data analyst" -senior', REPORTS! checks
capitals and punctuation. The title contains "data analyst" and the
advert never mentions "senior".

Actual results: 13/13 passed.
"""
import unittest

from jobfinder.search import match_vacancy_keywords

VACANCY = {"title": "Junior Data Analyst",
           "organisation": "Foxton Analytics",
           "location": "Leicester",
           "description": "Prepare weekly reports using SQL and Excel."}


class TestMatchVacancyKeywordsEP(unittest.TestCase):

    def test_ec1_blank_query(self):
        self.assertEqual("Error: type at least one word to search for",
                         match_vacancy_keywords("   ", VACANCY))

    def test_ec2_query_too_long(self):
        query = "reports " * 20         # 160 characters
        self.assertEqual("Error: the search is longer than 100 characters",
                         match_vacancy_keywords(query, VACANCY))

    def test_ec3_quotation_mark_left_open(self):
        self.assertEqual("Error: a quotation mark has not been closed",
                         match_vacancy_keywords('"data analyst', VACANCY))

    def test_ec4_minus_without_a_word(self):
        self.assertEqual("Error: put a word straight after the minus sign",
                         match_vacancy_keywords("analyst - senior", VACANCY))

    def test_ec5_word_required_and_excluded(self):
        self.assertEqual("Error: 'sql' is both required and excluded",
                         match_vacancy_keywords("sql -sql", VACANCY))

    def test_ec6_ec8_ec10_ec13_valid_classes_together(self):
        self.assertEqual("Match",
                         match_vacancy_keywords(
                             'REPORTS! "data analyst" -senior', VACANCY))

    def test_ec7_word_not_in_the_vacancy(self):
        self.assertEqual("No match: the word 'python' was not found",
                         match_vacancy_keywords("python", VACANCY))

    def test_ec9_phrase_words_not_together(self):
        # The advert contains both words, but they are far apart.
        self.assertEqual("No match: the phrase 'data reports' was not found",
                         match_vacancy_keywords('"data reports"', VACANCY))

    def test_ec11_excluded_word_in_the_vacancy(self):
        self.assertEqual("No match: contains the excluded term 'excel'",
                         match_vacancy_keywords("analyst -excel", VACANCY))

    def test_ec12_vacancy_with_no_text(self):
        empty_vacancy = {"title": "", "organisation": "", "location": "",
                         "description": ""}
        self.assertEqual("No match: the vacancy has no text to search",
                         match_vacancy_keywords("analyst", empty_vacancy))

    def test_ec14_phrase_split_over_two_fields(self):
        # The title ends in "analyst" and the employer starts with "foxton".
        self.assertEqual("No match: the phrase 'analyst foxton' was not "
                         "found",
                         match_vacancy_keywords('"analyst foxton"', VACANCY))

    def test_ec15_word_in_quotation_marks_in_the_vacancy(self):
        vacancy = {"title": "Web Developer", "organisation": "Webfix",
                   "location": "Leicester",
                   "description": 'Join our "agile" team.'}
        self.assertEqual("Match", match_vacancy_keywords("agile", vacancy))

    def test_ec16_field_with_no_value(self):
        vacancy = {"title": "Web Developer", "organisation": "Webfix",
                   "location": None, "description": "Join our team."}
        self.assertEqual("No match: the word 'none' was not found",
                         match_vacancy_keywords("none", vacancy))


if __name__ == "__main__":
    unittest.main()
