"""US21 - concolic testing with observed decision traces.
Test layout follows the shared unittest structure used for the other stories.
"""
import ast
import inspect
import json
import textwrap
import unittest
from unittest.mock import patch

from jobfinder.applications import start_application
from jr479.test.whitebox.symbolic_execution.US21_SE_test_start_application import (
    DraftFixture, SEED, TODAY, case_inputs, check_symbolic_case, expected_result,
    solve_path, symbolic_trace
)


def concrete_trace(fixture, case):
    # Trace the actual function in memory without changing applications.py.
    tree = ast.parse(textwrap.dedent(inspect.getsource(start_application)))
    decisions = sorted((node for node in ast.walk(tree) if isinstance(node, ast.If)),
                       key=lambda node: node.lineno)
    if len(decisions) != 10:
        raise AssertionError("US21 has changed; check the decision model")
    trace = []

    def record(number, outcome):
        trace.append((number, bool(outcome)))
        return outcome

    for number, node in enumerate(decisions, 1):
        node.test = ast.copy_location(
            ast.Call(func=ast.Name(id="_cc_record", ctx=ast.Load()),
                     args=[ast.Constant(number), node.test], keywords=[]),
            node.test)
    ast.fix_missing_locations(tree)
    scope = dict(start_application.__globals__)
    scope["_cc_record"] = record
    exec(compile(tree, "<US21 trace>", "exec"), scope)

    user, vacancy, profile, apps = case_inputs(fixture, case)
    fixture.data.write_text(json.dumps({"applications": apps}), encoding="utf-8")
    target = fixture.data if case.save_ok else fixture.root / "absent" / "data.json"
    with patch("jobfinder.DATA_FILE", str(target)):
        result = scope["start_application"](user, vacancy, profile, apps, TODAY)
    return tuple(trace), result


class TestStartApplicationConcolicTesting(DraftFixture):
    def check_run(self, case):
        path, result = concrete_trace(self, case)
        self.assertEqual(path, symbolic_trace(case))
        self.assertEqual(result, expected_result(case)[0])
        # Also execute the original function for coverage and state checks.
        check_symbolic_case(self, case)
        return path

    def test_CC01_explore_paths_from_seed(self):
        pending = [SEED]
        scheduled = {symbolic_trace(SEED)}
        seen = set()
        attempted = set()
        while pending:
            path = self.check_run(pending.pop())
            seen.add(path)
            # Keep the earlier outcomes and flip one observed decision.
            for index in range(len(path) - 1, -1, -1):
                number, outcome = path[index]
                alternative = path[:index] + ((number, not outcome),)
                if alternative in attempted:
                    continue
                attempted.add(alternative)
                case = solve_path(alternative)
                if case is not None and symbolic_trace(case) not in scheduled:
                    scheduled.add(symbolic_trace(case))
                    pending.append(case)
        self.assertEqual(len(seen), 15)

    def test_CC02_refine_existing_application_inputs(self):
        for status in ("withdrawn", "unsuccessful", "draft", "submitted"):
            with self.subTest(status=status):
                self.check_run(SEED._replace(previous=status))

    def test_CC03_refine_dates_and_warning_inputs(self):
        for case in (SEED._replace(deadline=""),
                     SEED._replace(deadline=TODAY, publish=TODAY),
                     SEED._replace(cv="missing", profile="blank_all"),
                     SEED._replace(cv="absent", save_ok=False)):
            with self.subTest(case=case):
                self.check_run(case)


if __name__ == "__main__":
    unittest.main()
