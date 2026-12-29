"""US11 black-box tests for match_vacancy_keywords.

Technique: Category Partition Method
Tools: TSLGenerator for the frames, unittest for the tests

TSLgenerator-linux us11_categories.txt -o us11_frames.tsl

Tests 1 to 13 follow us11_frames.tsl in order. In frame 7, both words
appear in the advert but they are too far apart to match the phrase.

Frame     Expected result
1         Error: type at least one word to search for
2         Error: the search is longer than 100 characters
3         Error: a quotation mark has not been closed
4         Error: put a word straight after the minus sign
5         Error: 'python' is both required and excluded
6         No match: the word 'java' was not found
7         No match: the phrase 'python pipeline' was not found
8         No match: contains the excluded term 'remote'
9         No match: the vacancy has no text to search
10 to 13  Match

Actual results: 13/13 passed.
"""
import unittest

from jobfinder.search import match_vacancy_keywords

VACANCY = {"title": "Python Developer",
           "organisation": "Foxton Analytics",
           "location": "Remote",
           "description": "Build and test Python services for our data "
                          "pipeline."}


class TestMatchVacancyKeywordsCategoryPartition(unittest.TestCase):

    def test_frame_1_blank_query(self):
        # Test Case 1 <error>  Query length: blank
        self.assertEqual("Error: type at least one word to search for",
                         match_vacancy_keywords("", VACANCY))

    def test_frame_2_query_over_100_characters(self):
        # Test Case 2 <error>  Query length: more than 100 characters
        query = "python developer " * 7       # 119 characters
        self.assertEqual("Error: the search is longer than 100 characters",
                         match_vacancy_keywords(query, VACANCY))

    def test_frame_3_quotation_mark_left_open(self):
        # Test Case 3 <error>  Quotation marks: one left open
        self.assertEqual("Error: a quotation mark has not been closed",
                         match_vacancy_keywords('python "data pipeline',
                                                VACANCY))

    def test_frame_4_minus_on_its_own(self):
        # Test Case 4 <error>  Excluded term: minus on its own
        self.assertEqual("Error: put a word straight after the minus sign",
                         match_vacancy_keywords("python -", VACANCY))

    def test_frame_5_excluded_word_is_also_required(self):
        # Test Case 5 <error>  Excluded term: same as a required word
        self.assertEqual("Error: 'python' is both required and excluded",
                         match_vacancy_keywords("python -python", VACANCY))

    def test_frame_6_one_required_word_missing(self):
        # Test Case 6 <single>  Required words: one not in the vacancy
        self.assertEqual("No match: the word 'java' was not found",
                         match_vacancy_keywords("developer java", VACANCY))

    def test_frame_7_phrase_words_not_together(self):
        # Test Case 7 <single>  Phrase in vacancy: words there but not
        # together
        self.assertEqual(
            "No match: the phrase 'python pipeline' was not found",
            match_vacancy_keywords('"python pipeline"', VACANCY))

    def test_frame_8_excluded_word_is_in_the_vacancy(self):
        # Test Case 8 <single>  Excluded word in vacancy: there
        self.assertEqual("No match: contains the excluded term 'remote'",
                         match_vacancy_keywords("python -remote", VACANCY))

    def test_frame_9_vacancy_with_no_text(self):
        # Test Case 9 <single>  Vacancy text: no text at all
        self.assertEqual("No match: the vacancy has no text to search",
                         match_vacancy_keywords("python", {}))

    def test_frame_10_plain_words(self):
        # Test Case 10 (Key = 3.1.1.1.0.0.1.)
        self.assertEqual("Match",
                         match_vacancy_keywords("python developer", VACANCY))

    def test_frame_11_words_and_an_excluded_word(self):
        # Test Case 11 (Key = 3.1.2.1.0.1.1.)
        self.assertEqual("Match",
                         match_vacancy_keywords("python -senior", VACANCY))

    def test_frame_12_words_and_a_phrase(self):
        # Test Case 12 (Key = 3.2.1.1.1.0.1.)
        self.assertEqual("Match",
                         match_vacancy_keywords('developer "data pipeline"',
                                                VACANCY))

    def test_frame_13_words_a_phrase_and_an_excluded_word(self):
        # Test Case 13 (Key = 3.2.2.1.1.1.1.)
        self.assertEqual(
            "Match",
            match_vacancy_keywords('python "data pipeline" -senior',
                                   VACANCY))


if __name__ == "__main__":
    unittest.main()
