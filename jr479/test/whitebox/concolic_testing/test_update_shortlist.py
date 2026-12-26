import ast
import inspect
import textwrap
import unittest
from copy import deepcopy

from jobfinder.applications import update_shortlist
from jr479.test.whitebox.symbolic_execution.test_update_shortlist import (
    make_data, predicates, solve_path
)


SEED = ("add", "published", "absent", 3, 10, False)


def concrete_trace(values):
    """Record the decisions actually reached by a concrete execution.

    Instrument an in-memory copy, leaving the repository and coverage
    tracer untouched. Wrapping the complete condition preserves its
    short-circuit evaluation.
    """
    source = textwrap.dedent(inspect.getsource(update_shortlist))
    tree = ast.parse(source)
    decisions = [node for node in tree.body[0].body
                 if isinstance(node, ast.If)]
    if len(decisions) != 11:
        raise AssertionError("US19 decision model needs updating")

    outcomes = []

    def record(number, result):
        outcomes.append((number, bool(result)))
        return result

    for number, node in enumerate(decisions, 1):
        wrapped = ast.Call(
            func=ast.Name(id="_cc_record", ctx=ast.Load()),
            args=[ast.Constant(number), node.test],
            keywords=[]
        )
        node.test = ast.copy_location(wrapped, node.test)

    ast.fix_missing_locations(tree)
    namespace = dict(update_shortlist.__globals__)
    namespace["_cc_record"] = record
    exec(compile(tree, "<US19 concolic trace>", "exec"), namespace)
    instrumented = namespace["update_shortlist"]

    a, v, e, p, n, m = values
    shortlist, vacancies, applied_ids, _ = make_data(v, e, m)
    message = instrumented(shortlist, a, "V1", p, "x" * n,
                           vacancies, applied_ids)

    # The main decisions must be observed in sequential order.
    if [number for number, _ in outcomes] != list(range(1, len(outcomes) + 1)):
        raise AssertionError("Unexpected US19 decision order")
    return tuple(result for _, result in outcomes), message, shortlist


class TestUpdateShortlistConcolic(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Step 1: concretely execute the original seed to discover its path.
        cls.seed_pc, _, _ = concrete_trace(SEED)

    def check_run(self, values, expected_pc, expected_message, flags=None):
        self.assertIsNotNone(values, "No satisfying assignment found")
        actual_pc, traced_message, traced_shortlist = concrete_trace(values)
        self.assertEqual(actual_pc, expected_pc)
        self.assertEqual(actual_pc, predicates(*values)[:len(actual_pc)])

        # Also execute the real, unmodified function.
        a, v, e, p, n, m = values
        shortlist, vacancies, applied_ids, vacancy = make_data(v, e, m)
        before = deepcopy(shortlist)
        notes = "x" * n
        message = update_shortlist(shortlist, a, "V1", p, notes,
                                   vacancies, applied_ids)
        self.assertEqual(message, expected_message)
        self.assertEqual((message, shortlist),
                         (traced_message, traced_shortlist))

        if flags is None:
            self.assertEqual(shortlist, before)
        else:
            archived, applied = flags
            self.assertEqual(shortlist, [
                before[0],
                {"vacancy_id": "V1", "priority": p, "notes": notes,
                 "archived": archived, "applied": applied, "saved": vacancy}
            ])

    def check_flip(self, decision, expected, fixed=None, flags=None):
        """Step 2: negate one observed seed decision, keeping its prefix.

        Step 3: solve the new prefix. Step 4: execute and verify the new
        concrete input. Here a flipped guard terminates the path, except
        P11, which is the final successful decision.
        """
        index = decision - 1
        alternative = self.seed_pc[:index] + (not self.seed_pc[index],)
        values = solve_path(alternative, fixed)
        self.check_run(values, alternative, expected, flags)

    # Concrete seed: all eleven decisions False.
    def test_CC01_seed_success(self):
        self.check_run(SEED, (False,) * 11,
                       "Shortlist updated (add V1)", (False, False))

    # Negate the last observed decision, then work backwards through the seed.
    def test_CC02_negate_P11_mark_applied(self):
        self.check_flip(11, "Shortlist updated (add V1)",
                        fixed={"a": "add"}, flags=(False, True))

    def test_CC03_negate_P10_no_entry(self):
        self.check_flip(10, "Error: there is nothing on your shortlist to annotate",
                        fixed={"a": "annotate", "e": "absent"})

    def test_CC04_negate_P9_removed_listing(self):
        self.check_flip(9, "This listing has been removed, so it stays archived. "
                        "Saved details: Data Analyst at Example Ltd")

    def test_CC05_negate_P8_not_archived(self):
        self.check_flip(8, "Error: that entry is not archived")

    def test_CC06_negate_P7_already_archived(self):
        self.check_flip(7, "Error: that entry is already archived")

    def test_CC07_negate_P6_notes_too_long(self):
        self.check_flip(6, "Error: the notes are longer than 200 characters")

    def test_CC08_negate_P5_invalid_priority(self):
        self.check_flip(5, "Error: the priority must be from 1 (highest) to 5")

    def test_CC09_negate_P4_duplicate(self):
        self.check_flip(4, "Error: that vacancy is already on your shortlist")

    def test_CC10_negate_P3_unpublished(self):
        self.check_flip(3, "Error: that vacancy is not published")

    def test_CC11_negate_P2_closed(self):
        self.check_flip(2, "Error: that vacancy is closed")

    def test_CC12_negate_P1_missing(self):
        self.check_flip(1, "Error: that vacancy does not exist")

    # A second P10 solution exercises the unsupported-action helper path.
    def test_CC13_negate_P10_unsupported_action(self):
        self.check_flip(10, "Error: there is nothing on your shortlist to delete",
                        fixed={"a": "delete", "e": "active"})

    # Additional concrete seeds cover helper decisions on successful paths.
    def test_CC14_archive_active_seed(self):
        values = ("archive", "published", "active", 3, 10, False)
        self.check_run(values, self.seed_pc,
                       "Shortlist updated (archive V1)", (True, False))

    def test_CC15_restore_archived_seed(self):
        values = ("restore", "published", "archived", 3, 10, False)
        self.check_run(values, self.seed_pc,
                       "Shortlist updated (restore V1)", (False, False))

    def test_CC16_annotate_archived_seed(self):
        values = ("annotate", "published", "archived", 3, 10, False)
        self.check_run(values, self.seed_pc,
                       "Shortlist updated (annotate V1)", (True, False))


if __name__ == "__main__":
    unittest.main()
