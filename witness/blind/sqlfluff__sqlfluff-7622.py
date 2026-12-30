"""Issue 7622 requires SQLite RF06 to normalize existing keyword
quotes and to diagnose unsupported styles. Exercise mixed case in both
a column reference and an alias, then check error content without wording.
"""
CASES = [("backticks", True), ("braces", False)]

def probe(case):
    import re
    from sqlfluff import fix
    from sqlfluff.core import FluffConfig
    from sqlfluff.core.errors import SQLFluffUserError
    style, valid = case
    config = ("[sqlfluff]\ndialect = sqlite\nrules = RF06\n"
              "[sqlfluff:rules:references.quoting]\nprefer_quoted_keywords = True\n"
              f"prefer_quoted_keyword_style = {style}\n")
    sql = 'SELECT t."DaTe" AS datetime FROM events AS t'
    if valid:
        result = fix(sql, config=FluffConfig.from_string(config))
        return re.findall(r"`([^`]+)`", result), ["DaTe", "datetime"]
    try:
        fix(sql, config=FluffConfig.from_string(config))
    except (SQLFluffUserError, ValueError) as exc:
        return [s in str(exc) for s in (style, "double_quotes", "backticks")], [True] * 3
    return "accepted", [True] * 3
