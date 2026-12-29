"""US11 white-box tests for match_vacancy_keywords.

Technique: Mutation Testing
Tool: unittest.

The decision numbers refer to jobfinder/search.py.

Mutant  Decision  Operator  Original                Changed to
M1      2         ROR       len(query) > 100        len(query) >= 100
M2      3         AOR       count('"') % 2 == 1     count('"') / 2 == 1
M3      4         UOI       "" in excluded          not "" in excluded
M4      5         ROR       conflict != ""          conflict == ""
M5      7         SVR       found != ""             conflict != ""
M6      9         SVR       missing != ""           found != ""
M7      3         ROR       % 2 == 1                % 2 >= 1
M8      2         ABS       len(query) > 100        abs(len(query)) > 100

K marks a test that fails on the mutant.

        T1   T2   T3
M1      K    -    -
M2      -    K    -
M3      K    K    K
M4      K    K    K
M5      -    -    K
M6      -    K    -
M7      -    -    -
M8      -    -    -

M7 is equivalent. Dividing the quote count by 2 leaves a remainder
of 0 or 1. Both ">= 1" and "== 1" detect an odd number of quotes.

M8 is also equivalent. len(query) is never negative, so abs()
makes no difference.

Mutation score = killed / (total - equivalent) = 6 / (8 - 2) = 100%

M3 and M4 break all three searches. Each of M1, M2, M5 and M6 fails
just one test, so all three tests matter. M5 checks conflict at
decision 7 and M6 checks found at decision 9. Each variable is already
"" by then, so the excluded term or missing phrase goes unreported.

M1 survives the branch_testing tests because none uses exactly 100
characters. The function has no "and" or "or", so COR does not apply.

Expected results on the real code:
T1  Match (a search of 100 characters is allowed)
T2  No match: the phrase 'analyst data' was not found
T3  No match: contains the excluded term 'junior'

Actual results: 3/3 passed.
"""
import unittest

from jobfinder.search import match_vacancy_keywords

VACANCY = {"title": "Junior Data Analyst",
           "organisation": "Foxton Analytics",
           "location": "Leicester",
           "description": "Prepare weekly reports using SQL and Excel."}


class TestMatchVacancyKeywordsMutation(unittest.TestCase):

    def test_1_search_of_100_characters(self):
        # M1 rejects a query right on the 100-character limit.
        query = "sql " * 24 + "sql,"
        self.assertEqual(100, len(query))
        self.assertEqual("Match", match_vacancy_keywords(query, VACANCY))

    def test_2_phrase_in_wrong_order(self):
        # The advert has both words in the wrong order. M6 misses that
        # and returns "Match". M2 reports an unclosed quote even though
        # there's a pair.
        self.assertEqual("No match: the phrase 'analyst data' was not found",
                         match_vacancy_keywords('"analyst data"', VACANCY))

    def test_3_excluded_term_in_vacancy(self):
        # M5 checks conflict instead of found, so it misses "junior".
        self.assertEqual("No match: contains the excluded term 'junior'",
                         match_vacancy_keywords("sql -junior", VACANCY))


if __name__ == "__main__":
    unittest.main()
