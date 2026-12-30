"""The issue requires a wrapped aliased import to retain its opening
comment. Check isort.api.sort_code_string with one directive and then
a distinct nested comment too (isort.output tracks nested comments).
Only attachment and preservation matter, not whitespace or commas."""
CASES = [("type: ignore[attr-defined]", ""), ("check module", "keep alias")]

def probe(case):
    from isort.api import sort_code_string
    header, nested = case
    mod = "application.components.reporting.exporters"
    alias = "create_export_descriptor as make_descriptor"
    tail = "  # " + nested if nested else ""
    code = f"from {mod} import (  # {header}\n    {alias},{tail}\n)\n"
    result = sort_code_string(code, profile="black", line_length=80)
    marks = []
    for line in result.splitlines():
        body, sep, comment = line.partition("#")
        if sep:
            owner = "header" if body.startswith(f"from {mod} import ") else (
                "alias" if alias in body else "other")
            marks.append([owner, comment.strip()])
    want = [["header", header]]
    if nested:
        want.append(["alias", nested])
    return [marks, result.count(alias)], [want, 1]
