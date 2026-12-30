"""US24 - concolic testing with observed decision traces."""
import ast
import inspect
import textwrap
import unittest

from jobfinder.applications import prepare_application_preview
from jr479.test.whitebox.symbolic_execution.US24_SE_test_prepare_application_preview import (
    PreviewFixture, SEED, SEEDS, DECISIONS, domain, check_symbolic_case,
    solve_path, symbolic_trace
)


def concrete_trace(fixture, case):
    # Trace the actual function in memory without changing applications.py.
    tree = ast.parse(textwrap.dedent(inspect.getsource(prepare_application_preview)))
    decisions = sorted((node for node in ast.walk(tree) if isinstance(node, ast.If)),
                       key=lambda node: node.lineno)
    if len(decisions) != DECISIONS:
        raise AssertionError("US24 has changed. Check the decision model")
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
    scope = dict(prepare_application_preview.__globals__)
    scope["_cc_record"] = record
    exec(compile(tree, "<US24 trace>", "exec"), scope)

    result = check_symbolic_case(fixture, case, scope["prepare_application_preview"])
    return tuple(trace), result


class TestPrepareApplicationPreviewConcolicTesting(PreviewFixture):
    def check_run(self, case):
        path, result = concrete_trace(self, case)
        self.assertEqual(path, symbolic_trace(case))
        self.assertEqual(result, check_symbolic_case(self, case))
        return path

    def test_CC01_explore_paths_from_seeds(self):
        pending = list(SEEDS)
        scheduled = {symbolic_trace(case) for case in pending}
        seen = set()
        attempted = set()
        while pending:
            path = self.check_run(pending.pop())
            seen.add(path)
            # Flip one decision and keep the part of the path before it.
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
        self.assertEqual(seen, {symbolic_trace(case) for case in domain()})

    def test_CC02_early_return(self):
        self.check_run(SEED._replace(status="submitted"))

    def test_CC03_combined_changes(self):
        self.check_run(SEED._replace(cv="broken", letter="required", profile_new=True, closed=True))


if __name__ == "__main__":
    unittest.main()
