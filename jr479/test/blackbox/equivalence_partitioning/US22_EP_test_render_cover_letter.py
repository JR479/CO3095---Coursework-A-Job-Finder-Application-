"""US22 - equivalence partitioning."""
import unittest
from jobfinder.applications import COVER_LETTER_TEMPLATES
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


class TestRenderCoverLetterEquivalencePartitioning(LetterFixture):
    def test_EP01_valid_draft(self):
        self.check("Sam Taylor")

    def test_EP02_submitted(self):
        self.check(error=LOCKED, status="submitted")

    def test_EP03_unknown_template(self):
        self.check(error=UNKNOWN, key="missing")

    def test_EP04_blank_template(self):
        self.check(error=EMPTY, template="   ")

    def test_EP05_unclosed_brace(self):
        self.check(error=BRACES, template="Dear {name")

    def test_EP06_extra_brace(self):
        self.check(error=BRACES, template="Dear name}")

    def test_EP07_unsupported_field(self):
        self.check(error=UNSUPPORTED, template="{age}")

    def test_EP08_missing_name(self):
        self.check(error=required("name"), values={})

    def test_EP09_missing_job_title(self):
        self.check(error=required("job_title"), template="{job_title}", values={})

    def test_EP10_missing_company(self):
        self.check(error=required("company"), template="{company}", values={})

    def test_EP11_skill_omitted(self):
        self.check("Dear Sam", template="Dear {name}\nSkill: {skill}", values={"name": "Sam"})

    def test_EP12_referee_omitted(self):
        self.check("Hello", template="{referee} referred me\nHello", values={})

    def test_EP13_repeat_name(self):
        self.check("Sam Taylor / Sam Taylor", template="{name} / {name}")

    def test_EP14_keep_original(self):
        self.check(error=KEPT, old="Personal letter", confirm=False)

    def test_EP15_replace_original(self):
        self.check("Sam Taylor", old="Personal letter")

    def test_EP16_long_letter(self):
        self.check(error=TOO_LONG, template="a" * 2100)

    def test_EP17_short_template(self):
        self.check("Dear Fox Ltd,\nPlease accept my application for Analyst.\n"
                   "Kind regards,\nSam Taylor",
                   template=COVER_LETTER_TEMPLATES["short"])

    def test_EP18_standard_template_without_optional_lines(self):
        values = {"company": "Fox Ltd", "job_title": "Analyst", "name": "Sam"}
        self.check("Dear Fox Ltd recruitment team,\n"
                   "I would like to apply for the Analyst role.\n"
                   "I look forward to hearing from you.\nYours faithfully,\nSam",
                   values=values, template=COVER_LETTER_TEMPLATES["standard"])


if __name__ == "__main__":
    unittest.main()
