"""US22 - category partitioning."""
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


class TestRenderCoverLetterCategoryPartitioning(LetterFixture):
    def test_CP01_locked_missing_template(self):
        self.check(error=LOCKED, status="submitted", key="missing")

    def test_CP02_locked_blank_template(self):
        self.check(error=LOCKED, status="submitted", template="")

    def test_CP03_blank_keep_old(self):
        self.check(error=EMPTY, template=" ", old="old", confirm=False)

    def test_CP04_bad_syntax_no_values(self):
        self.check(error=BRACES, template="{name}{", values={})

    def test_CP05_unknown_with_value(self):
        self.check(error=UNSUPPORTED, template="{age}", values={"age": "24"})

    def test_CP06_missing_after_valid(self):
        self.check(error=required("company"), template="{name} at {company}", values={"name": "Sam"})

    def test_CP07_both_optional(self):
        self.check("SQL\nAlex\nSam Taylor", template="{skill}\n{referee}\n{name}")

    def test_CP08_neither_optional(self):
        self.check("Sam", template="{skill}\n{referee}\n{name}", values={"name": "Sam"})

    def test_CP09_valid_keep_old(self):
        self.check(error=KEPT, old="First draft", template="{skill}", confirm=False)

    def test_CP10_too_long_keep_old(self):
        self.check(error=TOO_LONG, template="a"*2001, old="First draft", confirm=False)

    def test_CP11_replace_with_trimmed(self):
        self.check("Sam", old="First draft", values={"name": "  Sam "})

    def test_CP12_company_and_role(self):
        self.check("Analyst at Fox Ltd", template="{job_title} at {company}")


if __name__ == "__main__":
    unittest.main()
