"""WHITE-BOX TEST: MUTATION TESTING for US07 save_qualification.
Technique: mutation testing. Small faults (mutants) are put into a copy
of the code using mutation operators. A mutant is killed if the test
cases give a different result for it.
Mutation score = killed mutants / total mutants (equivalent mutants,
which cannot change the result, are listed apart and not counted).
ROR changes a comparison, COR changes and/or, UOI adds or removes `not`,
SVR changes a value, SDL deletes a statement.
To print the score:
python -m rs865.test.whitebox.mutation_testing.test_save_qualification"""
import types
import unittest
from pathlib import Path

from jobfinder import accounts

TODAY = "2026-12-14"
NO_ITEM = "Error: there is no qualification with that id on your profile"
NO_TITLE = "Error: the qualification needs a title"
BAD_START = "Error: the start date must be a real date (YYYY-MM-DD)"
NO_AWARD = "Error: a completed qualification needs an award date"
AWARD_FIRST = "Error: the award date is before the start date"
FUTURE_AWARD = "Error: the award date is in the future"
STILL_ONGOING = ("Error: a course that is still ongoing cannot have a "
                 "result, an award date or an expiry date yet")
NO_EXPIRY = "Error: a degree does not expire, so leave the expiry date blank"
BAD_EXPIRY = "Error: the expiry date must be a real date (YYYY-MM-DD)"
EXPIRY_FIRST = "Error: the expiry date is before the award date"
DUPLICATE = "Error: this qualification is already on your profile"
SAVED = "Qualification saved: Food Hygiene"


def make_profile():
    """One completed qualification (U1-Q1) and one ongoing (U1-Q2)."""
    return {"id": "U1", "revision": 4, "qualifications": [
        {"id": "U1-Q1", "title": "First Aid", "type": "certificate",
         "start_date": "2023-02-27", "status": "completed",
         "award_date": "2023-03-01", "result": "Pass",
         "expiry_date": "2026-03-01"},
        {"id": "U1-Q2", "title": "Data Science", "type": "degree",
         "start_date": "2026-09-28", "status": "ongoing",
         "award_date": "", "result": "", "expiry_date": ""}]}


def make_item(**changes):
    """A valid new completed certificate, with any changes given."""
    item = {"id": "", "title": "Food Hygiene", "type": "certificate",
            "start_date": "2025-01-06", "status": "completed",
            "award_date": "2025-06-30", "result": "Pass",
            "expiry_date": ""}
    item.update(changes)
    return item

ONGOING = {"status": "ongoing", "award_date": "", "result": ""}
COPY = {"title": "First Aid", "start_date": "2023-02-27",
        "award_date": "2023-03-01"}       # the same award as U1-Q1


LATER = {"expiry_date": "2028-06-30"}

# The mutants are only put into these functions of accounts.py.
FUNCTIONS = ["_is_duplicate_award", "save_qualification"]

# (changes to a valid new certificate, expected message, what is stored)
#     "add" = added as U1-Q3, "edit" = replaces U1-Q1, None = no change
CASES = [
    ({}, SAVED, "add"),
    (ONGOING, SAVED, "add"),
    (LATER, SAVED, "add"),
    ({"type": "degree"}, SAVED, "add"),
    ({"id": "U1-Q1"}, SAVED, "edit"),
    (dict(COPY, id="U1-Q1"), "Qualification saved: First Aid", "edit"),
    ({"id": "U1-Q9"}, NO_ITEM, None),
    ({"title": ""}, NO_TITLE, None),
    ({"title": "  "}, NO_TITLE, None),
    ({"start_date": "2025-02-30"}, BAD_START, None),
    ({"award_date": ""}, NO_AWARD, None),
    ({"award_date": "2025-01-05"}, AWARD_FIRST, None),
    ({"award_date": "2025-01-06"}, SAVED, "add"),
    ({"award_date": TODAY}, SAVED, "add"),
    ({"award_date": "2026-12-15"}, FUTURE_AWARD, None),
    (dict(ONGOING, result="Pass"), STILL_ONGOING, None),
    (dict(ONGOING, result="  "), SAVED, "add"),
    (dict(ONGOING, award_date="2025-06-30"), STILL_ONGOING, None),
    (dict(ONGOING, **LATER), STILL_ONGOING, None),
    (dict(LATER, type="degree"), NO_EXPIRY, None),
    ({"expiry_date": "soon"}, BAD_EXPIRY, None),
    ({"expiry_date": "2025-06-29"}, EXPIRY_FIRST, None),
    ({"expiry_date": "2025-06-30"}, SAVED, "add"),
    (COPY, DUPLICATE, None),
    (dict(COPY, title="FIRST AID"), DUPLICATE, None),
    (dict(COPY, title="Food Hygiene"), SAVED, "add"),
    (dict(COPY, award_date="2023-03-02"), "Qualification saved: First Aid",
     "add"),
]

# (operator, old text in the code, new text)
MUTANTS = [
    # the id check
    ("ROR", 'item_id != ""', 'item_id == ""'),
    ("COR", 'and find_by_id(', 'or find_by_id('),
    ("ROR", 'item_id) is None', 'item_id) is not None'),
    # is it completed?
    ("ROR", '["status"] == "completed"', '["status"] != "completed"'),
    # decisions 1 and 2
    ("ROR", '["title"].strip() == ""', '["title"].strip() != ""'),
    ("SVR", '["title"].strip() == ""', '["title"] == ""'),
    ("ROR", 'to_date(qualification["start_date"]) is None',
     'to_date(qualification["start_date"]) is not None'),
    # decision 3
    ("COR", 'completed and to_date(award)', 'completed or to_date(award)'),
    ("UOI", 'if completed and to_date(award)',
     'if not completed and to_date(award)'),
    ("ROR", 'to_date(award) is None', 'to_date(award) is not None'),
    # decision 4
    ("COR", 'completed and award < ', 'completed or award < '),
    ("UOI", 'if completed and award < ', 'if not completed and award < '),
    ("ROR", 'award < qualification', 'award <= qualification'),
    ("ROR", 'award < qualification', 'award > qualification'),
    # decision 5
    ("COR", 'completed and award > today', 'completed or award > today'),
    ("ROR", 'award > today', 'award >= today'),
    ("ROR", 'award > today', 'award < today'),
    # decision 6
    ("UOI", 'if not completed and (', 'if completed and ('),
    ("COR", 'if not completed and (', 'if not completed or ('),
    ("ROR", '["result"].strip() != ""', '["result"].strip() == ""'),
    ("SVR", '["result"].strip() != ""', '["result"] != ""'),
    ("COR", 'or award != ""', 'and award != ""'),
    ("ROR", 'award != ""', 'award == ""'),
    ("COR", 'or expiry != ""', 'and expiry != ""'),
    ("ROR", 'or expiry != ""', 'or expiry == ""'),
    # decision 7
    ("ROR", 'expiry != "" and qualification["type"]',
     'expiry == "" and qualification["type"]'),
    ("COR", 'expiry != "" and qualification["type"]',
     'expiry != "" or qualification["type"]'),
    ("UOI", 'not in EXPIRING_TYPES', 'in EXPIRING_TYPES'),
    # decision 8
    ("ROR", 'expiry != "" and to_date(expiry)',
     'expiry == "" and to_date(expiry)'),
    ("COR", 'expiry != "" and to_date(expiry)',
     'expiry != "" or to_date(expiry)'),
    ("ROR", 'to_date(expiry) is None', 'to_date(expiry) is not None'),
    ("ROR", 'expiry != "" and expiry < award',
     'expiry == "" and expiry < award'),
    ("COR", 'expiry != "" and expiry < award',
     'expiry != "" or expiry < award'),
    ("ROR", 'expiry < award', 'expiry <= award'),
    ("ROR", 'expiry < award', 'expiry > award'),
    # decision 9 and storing it
    ("UOI", 'if _is_duplicate_award(', 'if not _is_duplicate_award('),
    ("SVR", 'profile["id"] + "-Q"', 'profile["id"] + "-J"'),
    ("SDL", 'profile["revision"] = profile["revision"] + 1', 'pass'),
    ("SVR", 'profile["revision"] + 1', 'profile["revision"] + 2'),
    # helper _is_duplicate_award
    ("ROR", 'other["id"] != qualification.get("id", "")',
     'other["id"] == qualification.get("id", "")'),
    ("COR", 'and other["title"]', 'or other["title"]'),
    ("COR", 'and other["award_date"]', 'or other["award_date"]'),
    ("SVR", 'qualification["title"].lower()', 'qualification["title"]'),
    ("ROR", 'other["award_date"] == qualification["award_date"]',
     'other["award_date"] != qualification["award_date"]'),
    ("SVR", 'return True', 'return False'),
    ("SVR", 'return False', 'return True'),
]

# Changes that cannot alter the result of any input (equivalent mutants).
EQUIVALENT = [
    # "" comes before every other text, so "not empty" = "after empty"
    ("ROR", 'expiry != "" and to_date(expiry)',
     'expiry > "" and to_date(expiry)'),
    # neither half changes anything, so their order does not matter
    ("COR", 'completed and award > today', 'award > today and completed'),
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
            wanted["qualifications"].append(
                make_item(**dict(changes, id="U1-Q3")))
        elif stored == "edit":
            wanted["qualifications"][0] = make_item(**changes)
        if stored is not None:
            wanted["revision"] = 5
        try:
            message = module.save_qualification(
                profile, make_item(**changes), TODAY)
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


class TestQualificationMutation(unittest.TestCase):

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
