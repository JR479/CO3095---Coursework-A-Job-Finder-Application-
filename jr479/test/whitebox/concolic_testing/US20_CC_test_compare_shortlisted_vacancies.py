"""US20 concolic testing.
Run a valid concrete seed, capture its actual decisions, flip an observed
condition and solve the altered path prefix. Repeat for discovered paths.

The symbolic model is shared with the US20 SE suite. Tracing uses an
in-memory copy of the actual function; the real function is also run
unchanged for coverage and checked against the expected result.
"""
import ast
import inspect
import textwrap
import unittest
from copy import deepcopy

from jobfinder.applications import compare_shortlisted_vacancies
from jr479.test.whitebox.symbolic_execution.US20_SE_test_compare_shortlisted_vacancies import (
    SEED, build_case, expected_result, solve_path, symbolic_trace
)


def concrete_trace(case):
    """Instrument the actual if/elif expressions in source order."""
    tree = ast.parse(textwrap.dedent(inspect.getsource(compare_shortlisted_vacancies)))
    decisions = sorted((node for node in ast.walk(tree) if isinstance(node, ast.If)),
                       key=lambda node: node.lineno)
    if len(decisions) != 10:
        raise AssertionError("The US20 decision model needs updating")
    trace = []

    def record(number, result):
        trace.append((number, bool(result)))
        return result

    for number, node in enumerate(decisions, 1):
        node.test = ast.copy_location(
            ast.Call(func=ast.Name(id="_cc_record", ctx=ast.Load()),
                     args=[ast.Constant(number), node.test], keywords=[]),
            node.test)
    ast.fix_missing_locations(tree)
    namespace = dict(compare_shortlisted_vacancies.__globals__)
    namespace["_cc_record"] = record
    exec(compile(tree, "<US20 concolic trace>", "exec"), namespace)
    ids, shortlist, vacancies, _ = build_case(case)
    result = namespace["compare_shortlisted_vacancies"](
        ids, shortlist, vacancies, case.include)
    return tuple(trace), result


class TestCompareShortlistConcolicTesting(unittest.TestCase):

    def check_run(self, case):
        actual_path, traced_result = concrete_trace(case)
        self.assertEqual(actual_path, symbolic_trace(case))
        ids, shortlist, vacancies, rows = build_case(case)
        before = deepcopy((shortlist, vacancies))
        result = compare_shortlisted_vacancies(ids, shortlist, vacancies, case.include)
        self.assertEqual(result, traced_result)
        self.assertEqual(result, expected_result(case, actual_path, ids, rows))
        self.assertEqual((shortlist, vacancies), before)
        return actual_path

    def test_CC01_explore_paths_from_concrete_seed(self):
        # Use the observed seed path, rather than a prewritten list of runs.
        pending = [SEED]
        scheduled = {symbolic_trace(SEED)}
        seen = set()
        attempted = set()

        while pending:
            case = pending.pop()
            actual = self.check_run(case)
            seen.add(actual)

            # Preserve the executed prefix and negate the next decision.
            for index in range(len(actual) - 1, -1, -1):
                number, outcome = actual[index]
                alternative = actual[:index] + ((number, not outcome),)
                if alternative in attempted:
                    continue
                attempted.add(alternative)
                new_case = solve_path(alternative)
                # Some alternatives are infeasible in our fixed-first-row model.
                if new_case is not None:
                    new_path = symbolic_trace(new_case)
                    if new_path not in scheduled:
                        scheduled.add(new_path)
                        pending.append(new_case)

        # Five error paths and all 24 status/pay/requirements/deadline paths.
        self.assertEqual(len(seen), 29)

    def test_CC02_refine_pay_helper_inputs(self):
        # Same main paths, different concrete pay conversions.
        for pay in ("month", "hour", "min_only", "max_only", "no_hours", "other_unit"):
            with self.subTest(pay=pay):
                self.check_run(SEED._replace(pay=pay))

    def test_CC03_include_archived_seed(self):
        self.check_run(SEED._replace(archived=True, include=True))


if __name__ == "__main__":
    unittest.main()
