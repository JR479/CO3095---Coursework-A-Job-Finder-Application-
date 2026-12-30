"""US22 - random testing."""
import random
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


class TestRenderCoverLetterRandomTesting(LetterFixture):
    def setUp(self):
        super().setUp()
        self.rng = random.Random(22479)

    def test_RT01_random_lengths(self):
        for trial in range(60):
            length = self.rng.randint(1980, 2020)
            with self.subTest(trial=trial, length=length):
                name = "A" * length
                if length > 2000:
                    self.check(error=TOO_LONG, values={"name": name})
                else:
                    self.check(name, values={"name": name})

    def test_RT02_random_field_order(self):
        fields = {"name": "Sam", "company": "Foxton", "job_title": "Analyst",
                  "skill": "SQL", "referee": "Jo"}
        for trial in range(50):
            keys = self.rng.choices(list(fields), k=self.rng.randint(1, 12))
            with self.subTest(trial=trial, keys=keys):
                text = ", ".join("{" + key + "}" for key in keys)
                self.check(", ".join(fields[k] for k in keys), template=text, values=fields)

    def test_RT03_random_replacements(self):
        for trial in range(40):
            old = self.rng.choice(["", "First draft", "Personal edits"])
            confirm = self.rng.choice([True, False])
            with self.subTest(trial=trial, old=old, confirm=confirm):
                if old and not confirm:
                    self.check(error=KEPT, old=old, confirm=confirm)
                else:
                    self.check("Sam Taylor", old=old, confirm=confirm)

    def test_RT04_random_optional_lines(self):
        for trial in range(40):
            skill = self.rng.choice(["", "Python", "SQL"])
            referee = self.rng.choice(["", "Lee", "Jo"])
            lines = [s for s in ("Hello", skill, referee) if s]
            with self.subTest(trial=trial):
                self.check("\n".join(lines), template="Hello\n{skill}\n{referee}",
                           values={"skill": skill, "referee": referee})


if __name__ == "__main__":
    unittest.main()
