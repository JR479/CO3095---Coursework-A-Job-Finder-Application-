"""WHITE-BOX TEST: MUTATION TESTING for US06 save_employment_record.
Technique: mutation testing. Small faults (mutants) are put into a copy
of the code using mutation operators. A mutant is killed if the test
cases give a different result for it.
Mutation score = killed mutants / total mutants (equivalent mutants,
which cannot change the result, are listed apart and not counted).
ROR changes a comparison, COR changes and/or, UOI adds or removes `not`,
SVR changes a value, SDL deletes a statement.
To print the score:
python -m rs865.test.whitebox.mutation_testing.test_save_employment_record"""
import types
import unittest
from pathlib import Path

from jobfinder import accounts

TODAY = "2026-12-14"
NO_JOB = "Error: there is no job with that id on your profile"
BLANK = "Error: the employer and the job title are both needed"
BAD_START = "Error: the start date must be a real date (YYYY-MM-DD)"
FUTURE_START = "Error: the start date is in the future"
CURRENT_END = "Error: a current job cannot have an end date"
NEEDS_END = "Error: a past job needs an end date (YYYY-MM-DD)"
END_FIRST = "Error: the end date is before the start date"
FUTURE_END = "Error: a past job cannot end in the future"
DUPLICATE = "Error: this job is already on your profile"
SAVED = "Job saved: Barista at Corner Cafe"


def make_profile():
    """A profile with one past job (U1-J1) and one current job (U1-J2)."""
    return {"id": "U1", "revision": 4, "jobs": [
        {"id": "U1-J1", "employer": "City Library", "title": "Assistant",
         "start_date": "2023-06-01", "end_date": "2024-05-31",
         "current": False},
        {"id": "U1-J2", "employer": "DataWorks", "title": "Intern",
         "start_date": "2024-07-01", "end_date": "", "current": True}]}


def make_job(**changes):
    """A valid new past job, with any changes given."""
    job = {"id": "", "employer": "Corner Cafe", "title": "Barista",
           "start_date": "2025-01-10", "end_date": "2025-06-30",
           "current": False}
    job.update(changes)
    return job


CURRENT = {"current": True, "end_date": ""}
SAME = {"employer": "City Library", "title": "Assistant",
        "start_date": "2023-06-01"}       # the same job as U1-J1


# The mutants are only put into these functions of accounts.py.
FUNCTIONS = ["_store_item", "_is_duplicate_job", "save_employment_record"]

# (changes to a valid new past job, expected message, what is stored)
#     "add" = added as U1-J3, "edit" = replaces U1-J1, None = no change
CASES = [
    ({}, SAVED, "add"),
    (CURRENT, SAVED, "add"),
    ({"id": "U1-J1"}, SAVED, "edit"),
    (dict(SAME, id="U1-J1"), "Job saved: Assistant at City Library",
     "edit"),
    ({"id": "U1-J9"}, NO_JOB, None),
    ({"employer": ""}, BLANK, None),
    ({"employer": "  "}, BLANK, None),
    ({"title": ""}, BLANK, None),
    ({"title": "  "}, BLANK, None),
    ({"start_date": "2025-02-30"}, BAD_START, None),
    (dict(CURRENT, start_date="2026-12-15"), FUTURE_START, None),
    (dict(CURRENT, start_date=TODAY), SAVED, "add"),
    ({"current": True}, CURRENT_END, None),
    ({"end_date": ""}, NEEDS_END, None),
    ({"end_date": "2025-01-09"}, END_FIRST, None),
    ({"end_date": "2025-01-10"}, SAVED, "add"),
    ({"end_date": "2026-12-15"}, FUTURE_END, None),
    ({"end_date": TODAY}, SAVED, "add"),
    (SAME, DUPLICATE, None),
    (dict(SAME, employer="CITY LIBRARY"), DUPLICATE, None),
    (dict(SAME, title="ASSISTANT"), DUPLICATE, None),
    (dict(SAME, employer="Corner Cafe"),
     "Job saved: Assistant at Corner Cafe", "add"),
    (dict(SAME, title="Barista"), "Job saved: Barista at City Library",
     "add"),
    (dict(SAME, start_date="2023-06-02"),
     "Job saved: Assistant at City Library", "add"),
]

# (operator, old text in the code, new text)
MUTANTS = [
    # decision 1
    ("ROR", 'job.get("id", "") != "" and', 'job.get("id", "") == "" and'),
    ("COR", '!= "" and find_by_id(', '!= "" or find_by_id('),
    ("ROR", 'job["id"]) is None', 'job["id"]) is not None'),
    # decision 2
    ("COR", '== "" or job["title"]', '== "" and job["title"]'),
    ("ROR", 'job["employer"].strip() == ""',
     'job["employer"].strip() != ""'),
    ("ROR", 'job["title"].strip() == ""', 'job["title"].strip() != ""'),
    ("SVR", 'job["employer"].strip() == ""', 'job["employer"] == ""'),
    ("SVR", 'job["title"].strip() == ""', 'job["title"] == ""'),
    # decisions 3 and 4
    ("ROR", 'to_date(job["start_date"]) is None',
     'to_date(job["start_date"]) is not None'),
    ("ROR", 'job["start_date"] > today', 'job["start_date"] >= today'),
    ("ROR", 'job["start_date"] > today', 'job["start_date"] < today'),
    # decision 5
    ("COR", 'job["current"] and job["end_date"] != ""',
     'job["current"] or job["end_date"] != ""'),
    ("ROR", 'job["end_date"] != ""', 'job["end_date"] == ""'),
    ("UOI", 'if job["current"] and', 'if not job["current"] and'),
    # decision 6
    ("UOI", 'if not job["current"] and to_date', 'if job["current"] and '
     'to_date'),
    ("COR", 'job["current"] and to_date', 'job["current"] or to_date'),
    ("ROR", 'to_date(job["end_date"]) is None',
     'to_date(job["end_date"]) is not None'),
    # decision 7
    ("UOI", 'if not job["current"] and job["end_date"] <',
     'if job["current"] and job["end_date"] <'),
    ("COR", 'job["current"] and job["end_date"] <',
     'job["current"] or job["end_date"] <'),
    ("ROR", 'job["end_date"] < job["start_date"]',
     'job["end_date"] <= job["start_date"]'),
    ("ROR", 'job["end_date"] < job["start_date"]',
     'job["end_date"] > job["start_date"]'),
    # decision 8
    ("UOI", 'if not job["current"] and job["end_date"] >',
     'if job["current"] and job["end_date"] >'),
    ("COR", 'job["current"] and job["end_date"] >',
     'job["current"] or job["end_date"] >'),
    ("ROR", 'job["end_date"] > today', 'job["end_date"] >= today'),
    ("ROR", 'job["end_date"] > today', 'job["end_date"] < today'),
    # decision 9 and storing the job
    ("UOI", 'if _is_duplicate_job(', 'if not _is_duplicate_job('),
    ("SDL", '_store_item(jobs, job, profile["id"] + "-J")', 'pass'),
    ("SVR", 'profile["id"] + "-J"', 'profile["id"] + "-K"'),
    ("SDL", 'profile["revision"] = profile["revision"] + 1', 'pass'),
    ("SVR", 'profile["revision"] + 1', 'profile["revision"] + 2'),
    # helper _store_item
    ("ROR", 'if existing is None:', 'if existing is not None:'),
    ("SDL", 'items.append(item)', 'pass'),
    ("SDL", 'existing.update(item)', 'pass'),
    ("SVR", 'next_id(items, prefix)', 'prefix'),
    # helper _is_duplicate_job
    ("ROR", 'other["id"] != job.get("id", "")',
     'other["id"] == job.get("id", "")'),
    ("COR", 'and other["employer"]', 'or other["employer"]'),
    ("COR", 'and other["title"]', 'or other["title"]'),
    ("COR", 'and other["start_date"]', 'or other["start_date"]'),
    ("SVR", 'job["employer"].lower()', 'job["employer"]'),
    ("SVR", 'job["title"].lower()', 'job["title"]'),
    ("ROR", 'other["start_date"] == job["start_date"]',
     'other["start_date"] != job["start_date"]'),
    ("SVR", 'return True', 'return False'),
    ("SVR", 'return False', 'return True'),
]

# Changes that cannot alter the result of any input (equivalent mutants).
EQUIVALENT = [
    # "" comes before every other text, so "not empty" = "after empty"
    ("ROR", 'job["end_date"] != ""', 'job["end_date"] > ""'),
    # no stored job has the id "" or the id None
    ("SVR", 'item.get("id", "")', 'item.get("id")'),
]


def mutate(source, old, new):
    """Apply one mutation inside the first listed function that has it."""
    for name in FUNCTIONS:
        start = source.index("def " + name + "(")
        end = source.find("\ndef ", start)
        body = source[start:end]
        if old in body:
            return (source[:start] + body.replace(old, new, 1)
                    + source[end:])
    raise AssertionError("mutation target not found: " + old)


def load_module(old=None, new=None):
    """Copy of accounts.py with one mutation applied (none if old is None)."""
    source = Path(accounts.__file__).read_text(encoding="utf-8")
    if old is not None:
        source = mutate(source, old, new)
    module = types.ModuleType("mutant_accounts")
    exec(compile(source, "<mutant>", "exec"), module.__dict__)
    return module


def suite_passes(module):
    """True if the module gives the expected result for every case."""
    for changes, expected, stored in CASES:
        profile, wanted = make_profile(), make_profile()
        if stored == "add":
            wanted["jobs"].append(make_job(**dict(changes, id="U1-J3")))
        elif stored == "edit":
            wanted["jobs"][0] = make_job(**changes)
        if stored is not None:
            wanted["revision"] = 5
        try:
            message = module.save_employment_record(
                profile, make_job(**changes), TODAY)
        except Exception:        # a mutant that crashes is also killed
            return False
        if message != expected or profile != wanted:
            return False
    return True


def run_mutants(mutants=MUTANTS):
    """Return a list of (operator, new text, killed?) for every mutant."""
    results = []
    for operator, old, new in mutants:
        killed = not suite_passes(load_module(old, new))
        results.append((operator, new, killed))
    return results


class TestJobMutation(unittest.TestCase):

    def test_original_code_passes_every_case(self):
        self.assertTrue(suite_passes(load_module()))

    def test_every_mutant_is_killed(self):
        for operator, new, killed in run_mutants():
            with self.subTest(operator=operator, mutant=new):
                self.assertTrue(killed, "mutant survived: " + new)

    def test_equivalent_mutants_cannot_be_killed(self):
        for operator, new, killed in run_mutants(EQUIVALENT):
            with self.subTest(operator=operator, mutant=new):
                self.assertFalse(killed, "this mutant changes behaviour")

    def test_mutation_score_is_at_least_85_percent(self):
        results = run_mutants()
        score = sum(1 for r in results if r[2]) / len(results)
        self.assertGreaterEqual(score, 0.85)


if __name__ == "__main__":
    done = run_mutants()
    for operator, new, killed in done:
        print("KILLED  " if killed else "SURVIVED", operator, repr(new))
    print("Mutation score:", sum(1 for r in done if r[2]), "/", len(done))
    for operator, new, killed in run_mutants(EQUIVALENT):
        print("EQUIVALENT (not counted)", operator, repr(new))
    unittest.main()
