"""US22 - condition testing."""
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


class TestRenderCoverLetterConditionTesting(LetterFixture):
    def test_CT01_empty_required(self):
        self.check(error=required("name"), values={"name": "  "})

    def test_CT02_empty_optional(self):
        self.check("Hello", template="Hello\n{skill}", values={"skill": " "})

    def test_CT03_filled_required(self):
        self.check("Jo", values={"name": "Jo"})

    def test_CT04_filled_optional(self):
        self.check("SQL", template="{skill}")

    def test_CT05_existing_and_declined(self):
        self.check(error=KEPT, old="one", confirm=False)

    def test_CT06_existing_and_accepted(self):
        self.check("Sam Taylor", old="one", confirm=True)

    def test_CT07_absent_and_declined(self):
        self.check("Sam Taylor", confirm=False)

    def test_CT08_absent_and_accepted(self):
        self.check("Sam Taylor", confirm=True)

    def test_CT09_empty_placeholder(self):
        self.check(error=BRACES, template="{}")

    def test_CT10_nested_braces(self):
        self.check(error=BRACES, template="{{name}}")

    def test_CT11_unmatched_close(self):
        self.check(error=BRACES, template="}")

    def test_CT12_unmatched_open(self):
        self.check(error=BRACES, template="{")

    def test_CT13_blank_text(self):
        self.check(error=EMPTY, template="\t\n")

    def test_CT14_invalid_name(self):
        self.check(error=UNSUPPORTED, template="{age}")

    def test_CT15_unknown_template(self):
        self.check(error=UNKNOWN, key="missing")

    def test_CT16_locked(self):
        self.check(error=LOCKED, status="withdrawn")

    def test_CT17_too_long(self):
        self.check(error=TOO_LONG, template="x"*2001)


if __name__ == "__main__":
    unittest.main()
