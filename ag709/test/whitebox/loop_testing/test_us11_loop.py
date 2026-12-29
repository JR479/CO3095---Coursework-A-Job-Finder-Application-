"""US11 white-box tests for match_vacancy_keywords.

Technique: Loop Testing
Tools: unittest and coverage.py for the coverage report

The loops are in the helper functions. Each query changes how many words
or phrases a helper has to check.

  Loop A  _first_missing(words, text)    once for each required word
  Loop B  _first_found(excluded, text)   once for each excluded term
  Loop C  _first_missing(phrases, text)  once for each quoted phrase
  Loop D  _find_conflict(...)            once for each excluded term,
                                         before the vacancy is looked at
  Loop E  _split_query(query)            a nested loop: the outer loop
                                         goes round once for each part
                                         of the query between quotation
                                         marks, the inner loop once for
                                         each word of a part that is
                                         outside the marks
  Loop F  _find_conflict(...)            once for each quoted phrase,
                                         just before Loop D

In Loop E, _clean_words reads each part of the query. It also reads the
advert one field at a time. The tests give it 0, 1, 2, 3, 5 and 10 words.
_searchable_text checks all four fields even when some are blank.

The simple loops use 0, 1, 2 and m passes. For Loops A to D, putting the
missing or unwanted term last catches a loop that stops too soon. Loops A
and C both call _first_missing, so Loop C has one extra test with two
phrases. The tests for A and C also give Loop F 0, 1 and 2 passes. One
more query gives it 3.

Loop A can check up to 50 separate words (n). With one letter per word,
50 letters and 49 spaces use 99 of the 100 characters allowed. The tests
try 49, 50 and 51 words (n-1, n and n+1). At 51 words the query takes 101
characters. Decision 2 returns an error before Loop A can start.

The same limit applies to B, C, D and F. Minus signs and quotes take up
space too. For example, only 33 one-letter terms fit if each needs a
minus sign. The tests check the maximum for Loop A only.

Loop E has one loop inside another. With no quotes, even a blank query
splits into one part. This keeps the outer loop at one pass while the
inner loop checks different numbers of words. Adding quotes splits the
query into more parts.
  inner loop 0, 1, 2 and 5 passes   the blank query and the Loop A
  (outer loop one pass)             tests with 1, 2 and 5 words
  outer loop 2 passes               a quotation mark that is not closed
  outer loop 3 and 5 passes         one phrase and two phrases (the
                                    first Loop A test and the Loop C
                                    test)

Expected results:
  blank query                       Error: nothing to search for
  Loop A skipped, 1, 2, 5 and 49
  passes                            Match
  Loop A 50 passes                  No match: 'b' was not found
  Loop A 51 passes                  Error: too long
  Loop B 1 pass                     Match
  Loop B stops on the second pass   No match: excluded term 'sql'
  Loop B 4 passes                   No match: excluded term 'sql'
  Loop D stops on the second pass   Error: 'sql' is both required and
                                    excluded
  Loop C stops on the second pass   No match: the phrase 'sql
                                    pipelines' was not found
  Loop E outer loop 2 passes        Error: quotation mark not closed
  Loop F 3 passes                   Error: 'sql' is both required and
                                    excluded

Actual results: 15/15 passed.
"""
import unittest

from jobfinder.search import match_vacancy_keywords

VACANCY = {"title": "Data Engineer",
           "organisation": "Foxton Analytics",
           "location": "Leicester",
           "description": "Design data pipelines in Python and SQL for our "
                          "analysts."}
# The longest queries repeat the word "a" from this advert.
SHORT_ADVERT = {"title": "Tutor for a small group"}


class TestMatchVacancyKeywordsLoop(unittest.TestCase):

    def test_blank_query_stops_before_loops_a_to_d(self):
        # No words in Loop E, so decision 1 stops the search.
        self.assertEqual("Error: type at least one word to search for",
                         match_vacancy_keywords("", VACANCY))

    # Loop A: required words

    def test_loop_a_skipped_no_required_words(self):
        self.assertEqual("Match",
                         match_vacancy_keywords('"data engineer"', VACANCY))

    def test_loop_a_one_pass(self):
        self.assertEqual("Match", match_vacancy_keywords("python", VACANCY))

    def test_loop_a_two_passes(self):
        self.assertEqual("Match",
                         match_vacancy_keywords("python sql", VACANCY))

    def test_loop_a_five_passes(self):
        self.assertEqual("Match",
                         match_vacancy_keywords(
                             "python sql data pipelines leicester", VACANCY))

    def test_loop_a_49_passes(self):
        query = "a " * 48 + "a"
        self.assertEqual("Match",
                         match_vacancy_keywords(query, SHORT_ADVERT))

    def test_loop_a_50_passes_is_the_most(self):
        # Only word 50 is missing. Stopping at 49 would give "Match".
        query = "a " * 49 + "b"
        self.assertEqual(99, len(query))
        self.assertEqual("No match: the word 'b' was not found",
                         match_vacancy_keywords(query, SHORT_ADVERT))

    def test_loop_a_51_passes_cannot_happen(self):
        # Decision 2 rejects the 101 characters before Loop A starts.
        query = "a " * 50 + "a"
        self.assertEqual("Error: the search is longer than 100 characters",
                         match_vacancy_keywords(query, SHORT_ADVERT))

    # Loop B checks excluded words. Earlier queries have none.

    def test_loop_b_one_pass(self):
        self.assertEqual("Match",
                         match_vacancy_keywords("python -senior", VACANCY))

    def test_loop_b_two_passes_stops_on_the_second(self):
        self.assertEqual("No match: contains the excluded term 'sql'",
                         match_vacancy_keywords("python -senior -sql",
                                                VACANCY))

    def test_loop_b_four_passes(self):
        # The advert contains only the fourth word on the exclusion list.
        self.assertEqual("No match: contains the excluded term 'sql'",
                         match_vacancy_keywords(
                             "python -senior -java -london -sql",
                             VACANCY))

    # Loop D checks for words the query both asks for and rules out.

    def test_loop_d_stops_on_the_second_pass(self):
        self.assertEqual("Error: 'sql' is both required and excluded",
                         match_vacancy_keywords("python sql -java -sql",
                                                VACANCY))

    # Loop F collects words from phrases before Loop D checks for
    # conflicts. Loops A and C already cover 0, 1 and 2 phrases.

    def test_loop_f_three_passes(self):
        # Only the third phrase contains "sql".
        self.assertEqual("Error: 'sql' is both required and excluded",
                         match_vacancy_keywords(
                             '"data engineer" "design data" '
                             '"python and sql" -sql', VACANCY))

    # Loop C checks phrases. Earlier queries cover the case with none.

    def test_loop_c_two_passes_stops_on_the_second(self):
        # Skipping the second phrase would give a false match.
        self.assertEqual("No match: the phrase 'sql pipelines' was not "
                         "found",
                         match_vacancy_keywords(
                             '"data engineer" "sql pipelines"', VACANCY))

    def test_loop_e_outer_loop_two_passes(self):
        # The opening quote splits the query into two parts.
        self.assertEqual("Error: a quotation mark has not been closed",
                         match_vacancy_keywords('python "sql', VACANCY))


if __name__ == "__main__":
    unittest.main()
