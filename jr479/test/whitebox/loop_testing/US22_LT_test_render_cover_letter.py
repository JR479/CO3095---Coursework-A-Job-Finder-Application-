"""US22 - loop testing."""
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


class TestRenderCoverLetterLoopTesting(LetterFixture):
    def test_LT01_no_placeholders(self):
        self.check("Hello", template="Hello")

    def test_LT02_one_placeholder(self):
        self.check("Sam Taylor")

    def test_LT03_two_distinct(self):
        self.check("Sam Taylor SQL", template="{name} {skill}")

    def test_LT04_one_field_repeated(self):
        self.check("SQL" * 20, template="{skill}" * 20)

    def test_LT05_all_five(self):
        self.check("Sam Taylor|Analyst|Fox Ltd|SQL|Alex", template="{name}|{job_title}|{company}|{skill}|{referee}")

    def test_LT06_remove_first_line(self):
        self.check("Sam", template="{skill}\n{name}", values={"name": "Sam"})

    def test_LT07_remove_middle_line(self):
        self.check("A\nB", template="A\n{skill}\nB", values={})

    def test_LT08_remove_several_lines(self):
        self.check("End", template="{skill}\n{skill}\nEnd", values={})

    def test_LT09_two_omitted_values(self):
        self.check("End", template="{referee}\n{skill}\nEnd", values={})

    def test_LT10_stop_on_second_field(self):
        self.check(error=UNSUPPORTED, template="{name}{age}{skill}", old="Original")

    def test_LT11_stop_on_last_field(self):
        self.check(error=required("company"), template="{name}{skill}{company}", values={"name": "Sam"})


if __name__ == "__main__":
    unittest.main()
