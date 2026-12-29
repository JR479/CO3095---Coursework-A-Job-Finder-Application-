"""US11 white-box tests for match_vacancy_keywords.

Technique: Condition Testing
Tools: unittest and coverage.py for the coverage report

Test 8 looks for "manager", which is missing. In test 9 both words appear
in the advert, but "help desk" is the wrong way round for a search for
"desk help".

  C1  len(words + phrases + excluded) == 0
  C2  len(query) > MAX_QUERY_LENGTH
  C3  query.count('"') % 2 == 1
  C4  "" in excluded
  C5  conflict != ""
  C6  text == ""
  C7  found != ""
  C8  missing != ""      (a required word)
  C9  missing != ""      (a required phrase)

The search stops at the first true condition. Test 1 stops at C1, test 2
gets past C1 and stops at C2, and so on up to C9. In test 10 all nine
conditions are false.

Expected results: tests 1 to 5 get the "Error: ..." message that goes
with their condition, tests 6 to 9 get its "No match: ..." message
and test 10 gets "Match".

Actual results: 10/10 passed.
"""
import unittest

from jobfinder.search import match_vacancy_keywords

VACANCY = {"title": "IT Support Technician",
           "organisation": "Foxton Analytics",
           "location": "Leicester",
           "description": "Part-time help desk support for staff laptops "
                          "and accounts."}


class TestMatchVacancyKeywordsCondition(unittest.TestCase):

    def test_1_c1_true(self):
        # There is no text between the quotes.
        self.assertEqual("Error: type at least one word to search for",
                         match_vacancy_keywords('""', VACANCY))

    def test_2_c2_true(self):
        query = "support technician " * 6       # 114 characters
        self.assertEqual("Error: the search is longer than 100 characters",
                         match_vacancy_keywords(query, VACANCY))

    def test_3_c3_true(self):
        self.assertEqual("Error: a quotation mark has not been closed",
                         match_vacancy_keywords('"help desk" "support',
                                                VACANCY))

    def test_4_c4_true(self):
        self.assertEqual("Error: put a word straight after the minus sign",
                         match_vacancy_keywords("support -, laptops",
                                                VACANCY))

    def test_5_c5_true(self):
        self.assertEqual("Error: 'support' is both required and excluded",
                         match_vacancy_keywords("it support -SUPPORT",
                                                VACANCY))

    def test_6_c6_true(self):
        # Both fields are present, but neither contains a word.
        vacancy = {"title": "...", "description": "!"}
        self.assertEqual("No match: the vacancy has no text to search",
                         match_vacancy_keywords("support", vacancy))

    def test_7_c7_true(self):
        self.assertEqual("No match: contains the excluded term 'part-time'",
                         match_vacancy_keywords("support -part-time",
                                                VACANCY))

    def test_8_c8_true(self):
        self.assertEqual("No match: the word 'manager' was not found",
                         match_vacancy_keywords("support manager", VACANCY))

    def test_9_c9_true(self):
        self.assertEqual("No match: the phrase 'desk help' was not found",
                         match_vacancy_keywords('support "desk help"',
                                                VACANCY))

    def test_10_every_condition_false(self):
        self.assertEqual("Match",
                         match_vacancy_keywords('support "help desk" -senior',
                                                VACANCY))


if __name__ == "__main__":
    unittest.main()
