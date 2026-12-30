"""Issue 7615 uses PostgreSQL colon parameters next to casts. RF03's
qualified mode must still qualify a real column even when the same
identifier also occurs as a bound value. Limit fixes to RF03.
"""
CASES = [("qty", ":qty :: int"), ("code", "coalesce(:fallback::text, :other::text)")]


def probe(case):
    import re
    from sqlfluff import fix
    from sqlfluff.core import FluffConfig

    name, rhs = case
    cfg = FluffConfig.from_string(
        "[sqlfluff]\nrules = RF03\ntemplater = placeholder\ndialect = postgres\n"
        "[sqlfluff:templater:placeholder]\nparam_style = colon\n"
        "[sqlfluff:rules:references.consistent]\nsingle_table_references = qualified\n"
    )
    sql = f"SELECT t.id FROM items AS t WHERE {name} = {rhs}"
    out = fix(sql, config=cfg)
    def condition(s):
        return re.sub(r"\s+", "", s.lower().partition("where")[2])
    return condition(out), condition(f"WHERE t.{name} = {rhs}")
