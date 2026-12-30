"""SQLite references.quoting acceptance criteria. The base sqlite keyword
list includes DATE and DATETIME. Restrict to RF06 in sqlfluff.fix, including
conversion between existing quotes and the lint-only identifiers control."""
CASES = [
    ("date", "", "keywords", '"date"'),
    ("date", "backticks", "keywords", "\x60date\x60"),
    ('"date"', "backticks", "keywords", "\x60date\x60"),
    ("\x60date\x60", "double_quotes", "keywords", '"date"'),
    ("datetime", "double_quotes", "keywords", '"datetime"'),
    ("customcol", "", "identifiers", "customcol"),
    ("customcol", "", "keywords", "customcol"),
]
def probe(case):
    from sqlfluff import fix
    from sqlfluff.core import FluffConfig
    src, style, kind, expected = case
    config = f"[sqlfluff]\ndialect = sqlite\nrules = RF06\n[sqlfluff:rules:references.quoting]\nprefer_quoted_{kind} = True\n"
    if style:
        config += f"prefer_quoted_keyword_style = {style}\n"
    out = fix("SELECT 1 AS " + src, config=FluffConfig.from_string(config))
    return out.strip().split()[-1], expected
