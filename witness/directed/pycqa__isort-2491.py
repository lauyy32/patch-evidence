"""isort.api.sort_code_string must keep a wrapped from-line comment
on the module line, once. Vary wrapping mode and protect a separate
alias comment against being merged into the module comment."""
CASES = [(3, "local alias"), (0, "")]

def probe(case):
    from isort.api import sort_code_string
    from isort.wrap_modes import WrapModes
    mode, note = case
    module = "long_package_name.nested.feature_components"
    alias = "original_operation as renamed_operation"
    top = "type: ignore[attr-defined]"
    tail = "  # " + note if note else ""
    src = f"from {module} import (  # {top}\n    {alias},{tail}\n)\n"
    out = sort_code_string(src, multi_line_output=WrapModes(mode), line_length=72)
    lines = out.splitlines()
    actual = [out.count(alias), out.count(top),
              any(line.startswith("from " + module + " import ") and top in line for line in lines)]
    expected = [1, 1, True]
    if note:
        actual.extend([out.count(note), any(alias in line and note in line for line in lines)])
        expected.extend([1, True])
    return actual, expected
