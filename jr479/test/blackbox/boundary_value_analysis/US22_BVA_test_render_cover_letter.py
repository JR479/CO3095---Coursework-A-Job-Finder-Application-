"""US22 - boundary value analysis."""
import unittest
from copy import deepcopy

from jobfinder.applications import render_cover_letter

LOCKED = "Error: only a draft application can be changed"
UNKNOWN = "Error: there is no template called 'missing'"
EMPTY = "Error: that template is empty"
BRACES = "Error: the template has a mistake in its {placeholders}"
UNSUPPORTED = "Error: the template uses {age}, which is not supported"
TOO_LONG = "Error: the letter is longer than 2000 characters"
KEPT = "Your existing cover letter was kept"


def required(field):
    return "Error: a value is needed for {" + field + "}"


class LetterFixture(unittest.TestCase):
    def check(self, letter=None, error=None, template="{name}", values=None,
              status="draft", old="", confirm=True, key="letter",
              function=render_cover_letter):
        draft = {"id": "A1", "status": status, "revision": 2,
                 "cover_letter": old, "cv": {"version": 1}}
        if values is None:
            values = {"name": "Sam Taylor", "company": "Fox Ltd",
                      "job_title": "Analyst", "skill": "SQL", "referee": "Alex"}
        templates = {"letter": template}
        before, saved_templates, saved_values = deepcopy((draft, templates, values))
        actual = function(draft, key, templates, values, confirm)
        if error is None:
            self.assertIsNotNone(letter)
            expected = f"Cover letter written ({len(letter)} characters)"
            before.update(cover_letter=letter, revision=3)
        else:
            expected = error
        self.assertEqual(actual, expected)
        self.assertEqual(draft, before)
        self.assertEqual((templates, values), (saved_templates, saved_values))
        return actual


class TestRenderCoverLetterBoundaryValueAnalysis(LetterFixture):
    def test_BVA01_zero_characters(self):
        self.check(error=EMPTY, template="")

    def test_BVA02_one_character(self):
        self.check("a", template="a")

    def test_BVA03_below_limit(self):
        self.check("A" * 1999, template="A" * 1999)

    def test_BVA04_at_limit(self):
        self.check("A" * 2000, template="A" * 2000)

    def test_BVA05_above_limit(self):
        self.check(error=TOO_LONG, template="A" * 2001)

    def test_BVA06_expansion_at_limit(self):
        self.check("Hi " + "a" * 1997, template="Hi {name}", values={"name": "a" * 1997})

    def test_BVA07_expansion_over_limit(self):
        self.check(error=TOO_LONG, template="Hi {name}", values={"name": "a" * 1998})

    def test_BVA08_removal_before_length_check(self):
        self.check("x" * 2000, template="x" * 2000 + "\n{skill}", values={})

    def test_BVA09_empty_name(self):
        self.check(error=required("name"), values={"name": ""})

    def test_BVA10_single_letter_name(self):
        self.check("A", values={"name": " A "})

    def test_BVA11_one_char_existing(self):
        self.check(error=KEPT, old="x", confirm=False)

    def test_BVA12_empty_existing(self):
        self.check("Sam Taylor", old="", confirm=False)


if __name__ == "__main__":
    unittest.main()
