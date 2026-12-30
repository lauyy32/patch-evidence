"""Issue 7622 specifies the public RF06 option and its invalid-value error.
Exercise it through sqlfluff.fix, converting mixed quoted and bare SQLite
keywords together and checking the diagnostic without fixing its wording.
"""
CASES = [("backticks",), ("curly",)]


def probe(case):
    from sqlfluff import fix
    from sqlfluff.core import FluffConfig
    from sqlfluff.core.errors import SQLFluffUserError
    import re

    style, = case
    config = (
        "[sqlfluff]\ndialect = sqlite\nrules = RF06\n"
        "[sqlfluff:rules:references.quoting]\nprefer_quoted_keywords = True\n"
        f"prefer_quoted_keyword_style = {style}\n"
    )
    expected = ["`Date`", "`datetime`"] if style == "backticks" else [True, True, True]
    try:
        out = fix('SELECT 1 AS "Date", 2 AS datetime', config=FluffConfig.from_string(config))
    except SQLFluffUserError as exc:
        return [word in str(exc) for word in ("curly", "double_quotes", "backticks")], expected
    return re.findall(r"\bAS\s+([^,\s]+)", out, re.I), expected
