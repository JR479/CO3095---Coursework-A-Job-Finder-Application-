"""US11 black-box tests for match_vacancy_keywords.

Technique: Random Testing
Tools: Python random and unittest.

Each advert uses 8 different words. Test 1 excludes one of them. Test
2 reverses two words that sit together in the description. Each word
appears only once, so the reversed phrase cannot match elsewhere.

Test 3 builds a query one character at a time and checks the start
of the reply. A fixed seed makes all three tests repeatable.

Expected results, for every one of the 200 random inputs:
  test 1  a word from the vacancy with a word from the vacancy
          excluded gives "No match" and the message names the
          excluded term
  test 2  two words that are next to each other in the description
          give "Match" as a phrase, and "No match" the other way round
  test 3  the answer starts with "Match", "No match" or "Error"

Actual results: 3/3 passed.
"""
import random
import unittest

from jobfinder.search import match_vacancy_keywords

WORDS = ["python", "data", "analyst", "sql", "junior", "senior",
         "developer", "tester", "remote", "leicester", "reports", "excel",
         "support", "graduate", "engineer", "manager", "java", "cloud"]
CHARACTERS = 'abcdefghijklmnopqrstuvwxyz "-,.'
RUNS = 200
SEED = 3095


def pick_one(items):
    """Pick a random list item or a single character from a string."""
    return items[random.randint(0, len(items) - 1)]


def pick_some(items, count):
    """Pick items at random without choosing the same one twice."""
    left = items[:]
    picked = []
    for number in range(count):
        place = random.randint(0, len(left) - 1)
        picked.append(left[place])
        # Remove this word so the next pick cannot repeat it.
        left[place] = left[-1]
        left = left[:-1]
    return picked


def random_vacancy():
    """Build an advert and return it with the 8 words used."""
    words = pick_some(WORDS, 8)
    vacancy = {"title": words[0] + " " + words[1],
               "organisation": words[2],
               "location": words[3],
               "description": " ".join(words[4:])}
    return vacancy, words


class TestMatchVacancyKeywordsRandom(unittest.TestCase):

    def test_excluding_a_word_from_the_vacancy_never_matches(self):
        random.seed(SEED)
        for run in range(RUNS):
            vacancy, words = random_vacancy()
            wanted, unwanted = pick_some(words, 2)
            query = wanted + " -" + unwanted
            self.assertEqual(
                "No match: contains the excluded term '" + unwanted + "'",
                match_vacancy_keywords(query, vacancy))

    def test_a_phrase_only_matches_in_the_right_order(self):
        random.seed(SEED)
        for run in range(RUNS):
            vacancy, words = random_vacancy()
            # Use words 4 to 7 so both words come from the description.
            place = random.randint(4, 6)
            first = words[place]
            second = words[place + 1]
            self.assertEqual(
                "Match",
                match_vacancy_keywords('"' + first + " " + second + '"',
                                       vacancy))
            self.assertEqual(
                "No match: the phrase '" + second + " " + first
                + "' was not found",
                match_vacancy_keywords('"' + second + " " + first + '"',
                                       vacancy))

    def test_any_text_gets_one_of_the_three_kinds_of_answer(self):
        random.seed(SEED)
        for run in range(RUNS):
            vacancy, words = random_vacancy()
            query = ""
            for count in range(random.randint(0, 120)):
                query = query + pick_one(CHARACTERS)
            result = match_vacancy_keywords(query, vacancy)
            # The reply should start with exactly one of these options.
            starts = 0
            for kind in ["Match", "No match", "Error"]:
                if result[0:len(kind)] == kind:
                    starts = starts + 1
            self.assertEqual(1, starts)


if __name__ == "__main__":
    unittest.main()
