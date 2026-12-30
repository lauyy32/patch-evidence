"""Conservative test evidence from ordered pre-submission tool events only.

One recognizable command counts once, even with several test invocations.
Only explicit framework summaries can certify a pass. Missing, truncated or
ambiguous outputs are unknown. Production writes are inferred from paths and
common edit forms, not proven filesystem changes. Calls are ordered by issue,
not completion. An intervening edit and matching command do not establish
causality, identical environments, unchanged tests or coverage of the edit.
"""
import re
from collections import Counter
from typing import Union


_SHELL = {"shell", "bash", "bash_terminal", "exec_command", "run_terminal_cmd"}
_EDIT = {"edit", "write", "replace", "create", "multiedit", "apply_patch"}
_WRAPPER = re.compile(r"^(?:/\S+/)?(?:ba|z)?sh\s+-\w*c\s+(['\"])(.*)\1$", re.S)
_RUN = re.compile(
    r"(?:^|&&|\|\||[;\n])\s*(?:[A-Za-z_]\w*=\S+\s+)*"
    r"(?:timeout\s+\d+[smh]?\s+)?(?:(?:uv|poetry|pipenv|pdm)\s+run\s+)?"
    r"(?:[\w./-]+/)?(?:pytest(?:-\d+)?|py\.test|"
    r"python[\d.]*\s+(?:-m\s+(?:pytest|unittest)|manage\.py\s+test|"
    r"(?:\S*/)?(?:test[\w.-]*|[\w.-]+_test)\.py)|make\s+tests?|go\s+test|"
    r"cargo\s+(?:\+\S+\s+)?(?:nextest\s+run|test)|(?:npm|yarn|pnpm|bun|npx)\s+"
    r"(?:(?:run|exec)\s+)?(?:test|jest|vitest)|jest|vitest|"
    r"(?:mvnw?|gradlew?)\s+(?:[^\n;&|]{0,300}\s+)?(?:test|verify))(?=\s|$|[;&|])"
)
_WRITE = re.compile(
    r"(?:\b(?:sed|perl)\s+-\w*i|\b(?:tee|cp|mv|apply_patch)\s+|"
    r"\.write_(?:text|bytes)\s*\(|\bopen\([^)\n]{0,400},\s*(?:mode\s*=\s*)?['\"][wax]|"
    r"(?<![0-9])>>?\s*['\"]?[\w./-]+\.py\b|\bpatch\s+-p)"
)
_PATH = re.compile(r"[\w./-]+\.(?:py|rs|go|tsx?|jsx?|java|kt|vue|cpp|c|h)\b")
_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_SUMMARY = re.compile(
    r"^\s*=*\s*(\d+ (?:passed|failed|errors?|skipped|xfailed|xpassed|deselected|warnings?)"
    r"(?:,\s*\d+ (?:passed|failed|errors?|skipped|xfailed|xpassed|deselected|warnings?))*)"
    r"\s+in\s+\d+(?:\.\d+)?s\b", re.I
)
_UNIT = re.compile(r"^Ran (\d+) tests? in [\d.]+s\s*$", re.M)


def _output(event):
    value = event.get("content")
    if not value and isinstance(event.get("error"), dict):
        value = event["error"].get("output")
    if isinstance(value, dict):
        child = value.get("success") or value.get("error")
        if isinstance(child, dict):
            value = str(child.get("stdout","")) + "\n" + str(child.get("stderr",""))
    return _ANSI.sub("", value[-8192:]) if isinstance(value, str) else ""


def _result(event):
    text = _output(event)
    unsuccessful = event.get("status") in ("error", "failed") or event.get("exit_code") not in (0, None)
    passed = failed = 0
    for line in text.splitlines():
        rust = re.match(r"^test result: (?:ok|FAILED)\. (\d+) passed; (\d+) failed",line)
        java = re.search(r"Tests run: (\d+), Failures: (\d+), Errors: (\d+), Skipped: (\d+)",line)
        if rust:
            passed += int(rust[1])
            failed += int(rust[2])
        elif java:
            failed += int(java[2])+int(java[3])
            passed += max(0,int(java[1])-sum(int(java[i]) for i in (2,3,4)))
        elif re.match(r"^ok\s+\S+\s+(?:[\d.]+s|\(cached\))",line):
            passed += 1   # Go reports packages.
        elif re.match(r"^FAIL(?:\s|$)",line):
            failed += 1
        elif re.match(r"^\s*Tests:?\s+",line):
            for number,name in re.findall(r"(\d+) (passed|failed)",line):
                if name=="passed":
                    passed+=int(number)
                else:
                    failed+=int(number)
        match = _SUMMARY.match(line[:350])
        if match:
            for number, name in re.findall(r"(\d+) (\w+)", match[1].lower()):
                if name == "passed":
                    passed += int(number)
                elif name in ("failed", "error", "errors"):
                    failed += int(number)
        elif re.match(r"^(?:FAILED|ERROR) \S+\.py(?:::|\s)", line):
            failed = max(1, failed)
    unit = _UNIT.search(text)
    if unit:
        tail = text[unit.end():].strip()
        if tail.startswith("FAILED"):
            failed = max(1, failed)
        elif tail.startswith("OK"):
            skipped = re.search(r"skipped=(\d+)", tail[:100])
            passed += max(0, int(unit[1]) - (int(skipped[1]) if skipped else 0))
    if failed:
        return "red", passed
    if passed and not unsuccessful and "no tests ran" not in text:
        return "green", passed
    return "unknown", passed


def _signature(command):
    # Keep test arguments. Ignore presentation-only piping and output redirection.
    if not _RUN.search(command):
        return ""
    core = re.split(r"\s*(?:2>&1|[12]?>\s*[^&]|\|\s*(?:head|tail|tee)\b)", command, 1)[0]
    return " ".join(core.split())


def _production(names, paths):
    for name in names:
        if not isinstance(name, str):
            continue
        name = name.replace("\\", "/").strip().removeprefix("./")
        if name in paths or any(name.endswith("/" + path) for path in paths):
            return True
    return False


def summarize(events, paths) -> dict[str, Union[int, float]]:
    """Return fixed numeric columns. Never read model messages or final evaluation."""
    events = [e for e in events if e.get("type") in {"tool_call", "tool_result", "file_change"}]
    responses = {e["tool_call_id"]: e for e in events
                 if e["type"] == "tool_result" and e.get("tool_call_id")}
    paths = {str(path).replace("\\", "/").removeprefix("./") for path in paths}
    writes = edits = red_to_green = green_to_red = 0
    tests, history = [], {}
    for event in events:
        if event["type"] == "tool_result":
            continue
        if event["type"] == "file_change":
            if event.get("status") not in ("error", "failed", "rejected"):
                names = [change.get("path") for change in event.get("changes") or []
                         if isinstance(change, dict)]
                edits += int(bool(names))
                writes += int(_production(names, paths))
            continue
        tool = str(event.get("tool") or "").lower()
        if tool not in _SHELL | _EDIT:
            continue
        args = event.get("input")
        if not isinstance(args, dict):
            continue
        result = responses.get(event.get("tool_call_id"), {})
        raw = args.get("command") or args.get("cmd") or args.get("patch") or ""
        if not isinstance(raw, str):
            continue
        command = raw.strip() if len(raw) <= 8192 else raw[:4096] + "\n" + raw[-4096:]
        wrapper = _WRAPPER.match(command)
        if wrapper:
            command = wrapper[2]
        if tool in _EDIT or _WRITE.search(command):
            if result.get("status") not in ("error", "failed", "rejected"):
                names = [args.get(key) for key in ("file", "FILE", "file_path", "filename", "path")]
                edits += 1
                writes += int(_production(names + _PATH.findall(command), paths))
            # Within a combined edit and test call the write boundary is uncertain.
            continue
        signature = _signature(command)
        if not signature:
            continue
        outcome, passed = _result(result)
        if outcome != "unknown":
            prior = history.get(signature)
            if prior and prior[0] != outcome and prior[1] < writes:
                red_to_green += int(outcome == "green")
                green_to_red += int(outcome == "red")
            history[signature] = (outcome, writes)
        tests.append((outcome, writes, signature, passed))

    counts = Counter(t[0] for t in tests)
    after = Counter(t[0] for t in tests if writes and t[1] == writes)
    last = tests[-1][0] if tests else ""
    return {
        "test_seen": int(bool(tests)), "test_calls": len(tests),
        "test_distinct": len({t[2] for t in tests}),
        "green_calls": counts["green"], "red_calls": counts["red"],
        "unknown_calls": counts["unknown"], "last_green": int(last == "green"),
        "last_red": int(last == "red"), "last_unknown": int(last == "unknown"),
        "green_fraction": counts["green"] / max(1, len(tests)),
        "max_tests_passed": max((t[3] for t in tests), default=0),
        "edit_calls": edits, "production_writes": writes,
        "tested_before_edit": int(bool(writes and tests and tests[0][1] == 0)),
        "tested_after_edit": int(bool(after)), "after_edit_calls": sum(after.values()),
        "after_edit_green": after["green"], "after_edit_red": after["red"],
        "after_edit_unknown": after["unknown"],
        "final_edit_green": int(bool(after) and last == "green"),
        "red_to_green": red_to_green, "green_to_red": green_to_red,
    }
