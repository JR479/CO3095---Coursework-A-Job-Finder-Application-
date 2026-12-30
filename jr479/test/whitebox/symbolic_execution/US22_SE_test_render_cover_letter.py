"""US22 - symbolic execution using a bounded model."""
from collections import namedtuple
from functools import lru_cache
from itertools import product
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


Case = namedtuple("Case", "locked kind long old confirm")
SEED = Case(False, "name", False, False, True)
SEEDS = (SEED, SEED._replace(kind="plain"), SEED._replace(kind="both"))
DECISIONS = 9


def domain():
    kinds = ("missing", "blank", "broken", "unknown", "empty_name",
             "plain", "name", "skip", "both", "both_skip", "late_error")
    for values in product((False, True), kinds, (False, True), (False, True),
                          (False, True)):
        yield Case(*values)


def symbolic_trace(case):
    path = []

    def take(number, condition):
        path.append((number, bool(condition)))
        return condition

    if take(1, case.locked) or take(2, case.kind == "missing"):
        return tuple(path)
    if take(3, case.kind == "blank") or take(4, case.kind == "broken"):
        return tuple(path)

    # One pass per distinct placeholder.
    fields = {"plain": (), "unknown": ("unknown",), "empty_name": ("empty",),
              "name": ("filled",), "skip": ("skip",), "both": ("filled", "filled"),
              "both_skip": ("filled", "skip"), "late_error": ("filled", "unknown")}
    for field in fields[case.kind]:
        if take(5, field == "unknown") or take(6, field == "empty"):
            return tuple(path)
        take(7, field == "skip")
    if not take(8, case.long):
        take(9, case.old and not case.confirm)
    return tuple(path)


def check_symbolic_case(fixture, case, function=render_cover_letter):
    prefix = "x" * 2001 if case.long else "Hi"
    examples = {
        "missing": ("x", None, UNKNOWN),
        "blank": (" ", None, EMPTY),
        "broken": ("{", None, BRACES),
        "unknown": ("{age}", None, UNSUPPORTED),
        "empty_name": ("{name}", None, required("name")),
        "plain": ("", prefix, None),
        "name": (" {name}", prefix + " Sam", None),
        "skip": ("\n{skill}", prefix, None),
        "both": (" {name}\n{skill}", prefix + " Sam\nSQL", None),
        "both_skip": (" {name}\n{skill}", prefix + " Sam", None),
        "late_error": (" {name}{age}", None, UNSUPPORTED)
    }
    suffix, letter, error = examples[case.kind]
    template = suffix if case.kind == "blank" else prefix + suffix
    values = {"name": "Sam", "skill": "SQL"}
    if case.kind == "empty_name":
        values.pop("name")
    if case.kind in ("skip", "both_skip"):
        values.pop("skill")
    if case.locked:
        error = LOCKED
    elif not error and len(letter) > 2000:
        error = TOO_LONG
    elif not error and case.old and not case.confirm:
        error = KEPT
    return fixture.check(letter, error, template, values,
                         status="submitted" if case.locked else "draft",
                         old="First" if case.old else "", confirm=case.confirm,
                         key="missing" if case.kind == "missing" else "letter",
                         function=function)


@lru_cache(maxsize=1)
def witnesses():
    # Keep one example for each feasible prefix in the bounded model.
    examples = {}
    for case in domain():
        path = symbolic_trace(case)
        for end in range(len(path) + 1):
            examples.setdefault(path[:end], case)
    return examples


def solve_path(prefix):
    return witnesses().get(prefix)


class TestRenderCoverLetterSymbolicExecution(LetterFixture):
    def test_SE01_early_returns(self):
        for decision in range(1, 5):
            prefix = tuple((i, False) for i in range(1, decision)) + ((decision, True),)
            with self.subTest(path=prefix):
                case = solve_path(prefix)
                self.assertIsNotNone(case)
                self.assertEqual(symbolic_trace(case), prefix)
                check_symbolic_case(self, case)

    def test_SE02_feasible_paths(self):
        paths = {symbolic_trace(case) for case in domain()}
        for path in sorted(paths):
            with self.subTest(path=path):
                case = solve_path(path)
                self.assertIsNotNone(case)
                self.assertEqual(symbolic_trace(case), path)
                check_symbolic_case(self, case)
        outcomes = {step for path in paths for step in path}
        self.assertEqual(outcomes, set(product(range(1, DECISIONS + 1), (False, True))))

    def test_SE03_infeasible_prefix(self):
        self.assertIsNone(solve_path(((1, True), (2, False))))


if __name__ == "__main__":
    unittest.main()
