"""US11 white-box tests for match_vacancy_keywords (research component).

Technique: Concolic Testing
Tool: unittest runs one test per row. See __init__.py for the method.

Q is the query. W, P and X are its words, phrases and excluded terms.
V is the vacancy text. Run 1 finds "tester". Run 2 asks for the whole
phrase "tester wanted". The advert lacks that phrase, making c9 true.

The nine constraints, in the order the function checks them:
  c1  W, P and X are all empty
  c2  len(Q) > 100
  c3  Q has an odd number of quotation marks
  c4  "" is in X
  c5  a term of X is also required
  c6  V = ""
  c7  a term of X is in V
  c8  a word of W is not in V
  c9  a phrase of P is not in V

Run  Query                        Path seen                    Negated next
1    tester                       c1 to c9 all false           c9
2    "tester wanted"              c1 to c8 false, c9 true      c8
3    developer                    c1 to c7 false, c8 true      c7
4    tester -london               c1 to c6 false, c7 true      c6
5    tester (vacancy has no text) c1 to c5 false, c6 true      c5
6    tester -tester               c1 to c4 false, c5 true      c4
7    tester -                     c1 to c3 false, c4 true      c3
8    "tester                      c1, c2 false, c3 true        c2
9    tester repeated 15 times     c1 false, c2 true            c1
10   (empty query)                c1 true                      (nothing left)

Expected results by query
"Match" for run 1, the "No match: ..."
message of c9, c8, c7 and c6 for runs 2 to 5, and the "Error: ..."
message of c5, c4, c3, c2 and c1 for runs 6 to 10.

Actual results: 10/10 passed.
"""
import unittest

from jobfinder.search import match_vacancy_keywords

VACANCY = {"title": "Graduate Software Tester",
           "organisation": "Foxton Analytics",
           "location": "London",
           "description": "Plan and run manual tests for web applications. "
                          "Training is provided."}


class TestMatchVacancyKeywordsConcolic(unittest.TestCase):

    def test_run_1_first_input(self):
        self.assertEqual("Match", match_vacancy_keywords("tester", VACANCY))

    def test_run_2_phrase_not_in_vacancy(self):
        self.assertEqual(
            "No match: the phrase 'tester wanted' was not found",
            match_vacancy_keywords('"tester wanted"', VACANCY))

    def test_run_3_word_not_in_vacancy(self):
        self.assertEqual("No match: the word 'developer' was not found",
                         match_vacancy_keywords("developer", VACANCY))

    def test_run_4_excluded_term_in_vacancy(self):
        self.assertEqual("No match: contains the excluded term 'london'",
                         match_vacancy_keywords("tester -london", VACANCY))

    def test_run_5_vacancy_without_text(self):
        self.assertEqual("No match: the vacancy has no text to search",
                         match_vacancy_keywords("tester", {}))

    def test_run_6_term_required_and_excluded(self):
        self.assertEqual("Error: 'tester' is both required and excluded",
                         match_vacancy_keywords("tester -tester", VACANCY))

    def test_run_7_minus_with_no_term(self):
        self.assertEqual("Error: put a word straight after the minus sign",
                         match_vacancy_keywords("tester -", VACANCY))

    def test_run_8_quote_not_closed(self):
        self.assertEqual("Error: a quotation mark has not been closed",
                         match_vacancy_keywords('"tester', VACANCY))

    def test_run_9_query_too_long(self):
        query = "tester " * 15            # 105 characters
        self.assertEqual("Error: the search is longer than 100 characters",
                         match_vacancy_keywords(query, VACANCY))

    def test_run_10_empty_query(self):
        self.assertEqual("Error: type at least one word to search for",
                         match_vacancy_keywords("", VACANCY))


if __name__ == "__main__":
    unittest.main()
