"""US24 - symbolic execution using a bounded model."""
from collections import namedtuple
from functools import lru_cache
from itertools import product
import unittest
from copy import deepcopy

from jobfinder.applications import prepare_application_preview

TODAY = "2026-12-14"
MISSING = "There is no draft to preview"
LOCKED = "Only draft applications can be previewed"
CONTACT = "Your name, email and phone number are needed"
CV = "This vacancy needs a CV"
UNREADABLE = "Your CV file cannot be opened"
LETTER = "This vacancy needs a cover letter"
OPTIONAL = "No cover letter (it is optional)"
PROFILE = "Your profile has changed since the draft was made"
VACANCY = "The vacancy has changed since the draft was made"
CLOSED = "The vacancy is not taking applications"


class PreviewFixture(unittest.TestCase):
    def inputs(self, status="draft", name="Sam Taylor", email="sam@example.com",
               phone="123", cv="ready", cv_required=True, letter="My letter",
               required=False, profile_rev=2, vacancy_rev=3, advert="published",
               publish="2026-12-13", deadline="2026-12-15"):
        draft = {"id": "A1", "name": name, "email": email, "phone": phone,
                 "status": status, "profile_revision": 2, "vacancy_revision": 3,
                 "vacancy_title": "Analyst", "cover_letter": letter}
        profile = {"revision": profile_rev, "name": "New profile name"}
        vacancy = {"title": "Data Analyst", "revision": vacancy_rev,
                   "cv_required": cv_required, "cover_letter_required": required,
                   "status": advert, "publish_date": publish, "deadline": deadline}
        details = {"label": "Sam CV", "readable": cv == "ready"}
        return ({} if status == "missing" else draft,
                {} if profile_rev is None else profile,
                {} if advert == "removed" else vacancy,
                {} if cv == "absent" else details)

    def check(self, blocking=(), warnings=(), inputs=None, today=TODAY,
              function=prepare_application_preview, **changes):
        args = self.inputs(**changes) if inputs is None else inputs
        before = deepcopy(args)
        draft, _, vacancy, details = before
        preview, issues, notices = function(*args, today)
        self.assertEqual(args, before)
        self.assertEqual(issues, list(blocking))
        self.assertEqual(notices, list(warnings))
        if MISSING in blocking or LOCKED in blocking:
            self.assertEqual(preview, "")
        else:
            title = vacancy.get("title") or draft.get("vacancy_title") or "Unknown vacancy"
            cv = "none attached" if not details else details.get("label") or "attached CV"
            self.assertEqual(preview, "\n".join([
                f"Application for: {title}",
                "Name: " + (draft.get("name") or ""),
                "Email: " + (draft.get("email") or ""),
                "Phone: " + (draft.get("phone") or ""),
                f"CV: {cv}", "Cover letter:", draft.get("cover_letter") or "(none)"
            ]))
        return preview, issues, notices


Case = namedtuple("Case", "status incomplete cv letter profile_new changed closed")
SEED = Case("draft", False, "ready", "present", False, False, False)
SEEDS = (SEED,)
DECISIONS = 10


def domain():
    yield SEED._replace(status="missing")
    yield SEED._replace(status="submitted")
    flags = (False, True)
    for values in product(flags, ("ready", "absent", "broken"),
                          ("present", "optional", "required"), flags, flags, flags):
        yield Case("draft", *values)


def symbolic_trace(case):
    path = []

    def take(number, condition):
        path.append((number, bool(condition)))
        return condition

    if take(1, case.status == "missing") or take(2, case.status == "submitted"):
        return tuple(path)
    take(3, case.incomplete)
    take(4, case.cv == "absent")
    take(5, case.cv == "broken")
    if take(6, case.letter != "present"):
        take(7, case.letter == "required")
    take(8, case.profile_new)
    take(9, case.changed)
    take(10, case.closed)
    return tuple(path)


def check_symbolic_case(fixture, case, function=prepare_application_preview):
    issues = []
    warnings = []
    if case.status != "draft":
        issues.append(MISSING if case.status == "missing" else LOCKED)
    else:
        if case.incomplete:
            issues.append(CONTACT)
        if case.cv != "ready":
            issues.append(CV if case.cv == "absent" else UNREADABLE)
        if case.letter == "required":
            issues.append(LETTER)
        if case.closed:
            issues.append(CLOSED)
        if case.letter == "optional":
            warnings.append(OPTIONAL)
        if case.profile_new:
            warnings.append(PROFILE)
        if case.changed:
            warnings.append(VACANCY)
    return fixture.check(issues, warnings, status=case.status,
                         phone="" if case.incomplete else "123", cv=case.cv,
                         letter="Hello" if case.letter == "present" else "",
                         required=case.letter == "required",
                         profile_rev=3 if case.profile_new else 2,
                         vacancy_rev=4 if case.changed else 3,
                         advert="closed" if case.closed else "published",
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


class TestPrepareApplicationPreviewSymbolicExecution(PreviewFixture):
    def test_SE01_early_returns(self):
        for decision in range(1, 3):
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
