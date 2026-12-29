"""US11 white-box tests for match_vacancy_keywords (research component).

Technique: Symbolic Execution
Tool: unittest checks the examples for the path conditions below.

Symbols
  Q = the query
  W, P and X = required words, quoted phrases and excluded terms
                from _split_query(Q)
  V = the text from _searchable_text, with missing fields left blank

The first true check ends the search. For P1 to P9 the path condition
(PC) says that all earlier checks are false and this one is true.
If all nine are false, the vacancy matches. That gives ten leaves.

Path  Constraint added to the PC                  Expected result
P1    W, P and X are all empty                    Error: nothing to find
P2    len(Q) > 100                                Error: too long
P3    Q has an odd number of quotation marks      Error: quote not closed
P4    "" is in X                                  Error: minus without term
P5    a term of X is in W, or is a word of        Error: conflict
      a phrase in P
P6    V = ""                                      No match: no text
P7    a term of X is in V                         No match: excluded term
P8    a word of W is not in V                     No match: word
P9    a phrase of P is not in V                   No match: phrase
P10   (all nine constraints false)                Match

P2 uses one word of 101 letters. The word gets past the empty
search check, then the query fails the 100-character limit.

Actual results: 10/10 passed.
"""
import unittest

from jobfinder.search import match_vacancy_keywords

VACANCY = {"title": "Business Analyst",
           "organisation": "Foxton Analytics",
           "location": "London",
           "description": "Gather requirements from clients and write "
                          "them up for the developers."}


class TestMatchVacancyKeywordsSymbolic(unittest.TestCase):

    def test_p1_no_terms(self):
        # W = [], P = [], X = []
        self.assertEqual("Error: type at least one word to search for",
                         match_vacancy_keywords(" ", VACANCY))

    def test_p2_query_too_long(self):
        # W = one word of 101 letters, so len(Q) = 101
        self.assertEqual("Error: the search is longer than 100 characters",
                         match_vacancy_keywords("a" * 101, VACANCY))

    def test_p3_odd_number_of_quotes(self):
        # one quotation mark, P = ["analyst"]
        self.assertEqual("Error: a quotation mark has not been closed",
                         match_vacancy_keywords('"analyst', VACANCY))

    def test_p4_empty_excluded_term(self):
        # There is no word after the minus sign, so X = [""].
        self.assertEqual("Error: put a word straight after the minus sign",
                         match_vacancy_keywords("-", VACANCY))

    def test_p5_term_required_and_excluded(self):
        # W = ["analyst"], X = ["analyst"]
        self.assertEqual("Error: 'analyst' is both required and excluded",
                         match_vacancy_keywords("analyst -analyst", VACANCY))

    def test_p6_vacancy_text_empty(self):
        # W = ["analyst"], V = ""
        self.assertEqual("No match: the vacancy has no text to search",
                         match_vacancy_keywords("analyst", {}))

    def test_p7_excluded_term_in_text(self):
        # X = ["london"] and "london" is in V
        self.assertEqual("No match: contains the excluded term 'london'",
                         match_vacancy_keywords("-london", VACANCY))

    def test_p8_required_word_not_in_text(self):
        # W = ["tester"] and "tester" is not in V
        self.assertEqual("No match: the word 'tester' was not found",
                         match_vacancy_keywords("tester", VACANCY))

    def test_p9_phrase_not_in_text(self):
        # P = ["analyst business"]. V has the words in reverse order.
        self.assertEqual(
            "No match: the phrase 'analyst business' was not found",
            match_vacancy_keywords('"analyst business"', VACANCY))

    def test_p10_everything_satisfied(self):
        # W = ["clients"], P = ["business analyst"], X = ["tester"]
        self.assertEqual(
            "Match",
            match_vacancy_keywords('clients "business analyst" -tester',
                                   VACANCY))


if __name__ == "__main__":
    unittest.main()
