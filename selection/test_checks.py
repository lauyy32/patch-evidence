"""Synthetic traces only. No command or patch is executed."""
import unittest

if __package__:
    from .checks import summarize
else:
    from checks import summarize


PATHS = {"pkg/a.py"}
EDIT = [{"type": "file_change", "status": "completed", "changes": [{"path": "/repo/pkg/a.py"}]}]


def run_pair(key, cmd="pytest -q", output="1 passed in 0.23s", tool="bash_terminal"):
    return [{"type": "tool_call", "tool": tool, "input": {"command": cmd}, "tool_call_id": key},
            {"type": "tool_result", "tool_call_id": key, "content": output, "status": "success"}]


class TestChecks(unittest.TestCase):
    def test_empty_and_unrelated(self):
        events = run_pair("a", "pip install pytest") + run_pair("b", "echo pytest -q")
        events += [{"type": "assistant", "content": "All tests pass"},
                   {"type": "evaluation", "resolved": True}]
        self.assertEqual(summarize(events, PATHS), summarize([], PATHS))
        self.assertFalse(any(summarize(events, PATHS).values()))

    def test_red_green_matching_and_post_edit_invalidation(self):
        before = run_pair("a", "python -m pytest tests 2>&1 | tail -8")
        before[-1].update(content=None, status="error", error={"output": "== 1 failed, 3 passed in 1.2s =="})
        after = run_pair("b", "python -m pytest tests 2>&1 | tail -3", "4 passed in 1s")
        result = summarize(before + EDIT + after, PATHS)
        self.assertEqual((result["red_to_green"], result["after_edit_green"], result["final_edit_green"]), (1, 1, 1))
        self.assertEqual(result["max_tests_passed"], 4)
        self.assertEqual(summarize(before + after, PATHS)["red_to_green"], 0)
        self.assertEqual(summarize(before + EDIT + run_pair("x"), PATHS)["red_to_green"], 0)
        result = summarize(before + EDIT + after + EDIT, PATHS)
        self.assertEqual((result["last_green"], result["tested_after_edit"], result["final_edit_green"]), (1, 0, 0))

    def test_missing_and_uninformative_output(self):
        for out in ("0 passed in 1s", "ALL TESTS PASSED", "no tests ran", "pytest: command not found", ""):
            result = summarize(run_pair("a") + run_pair("b", output=out), PATHS)
            self.assertEqual((result["last_green"], result["last_unknown"]), (0, 1))
        self.assertEqual(summarize(run_pair("a")[:1], PATHS)["unknown_calls"], 1)

    def test_wrappers_and_edit_forms(self):
        for write in ({"type": "tool_call", "tool": "Edit", "input": {"file_path": "/repo/pkg/a.py"}},
                      {"type": "tool_call", "tool": "edit", "input": {"path": "pkg/a.py"}},
                      run_pair("w", "sed -i 's/A/B/' pkg/a.py")[0],
                      run_pair("w", "python - <<'PY'\nopen('pkg/a.py','w').write('')\nPY")[0]):
            test = run_pair("a", "/bin/bash -lc 'uv run python3 -m unittest discover'",
                            "Ran 2 tests in 0.41s\n\nOK (skipped=1)", "shell")
            result = summarize([write] + test, PATHS)
            self.assertEqual((result["production_writes"], result["final_edit_green"], result["max_tests_passed"]), (1, 1, 1))
        self.assertEqual(summarize(EDIT, {"other/a.py"})["production_writes"], 0)

    def test_output_joined_by_id_and_explicit_failure(self):
        a = run_pair("a", output="a" * 20000 + "\n===== 12 passed in 1.2s =====")
        b = run_pair("b", output="FAILED test_x.py::test_a - AssertionError")
        stats = summarize(a[:1] + EDIT + b[:1] + b[1:] + a[1:], PATHS)
        self.assertEqual((stats["green_to_red"], stats["last_red"], stats["after_edit_red"]), (1, 1, 1))
        self.assertEqual(stats["max_tests_passed"], 12)
        self.assertEqual(set(stats), set(summarize([], PATHS)))


if __name__ == "__main__":
    unittest.main()
