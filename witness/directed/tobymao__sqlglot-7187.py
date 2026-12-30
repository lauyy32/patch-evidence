"""Issue 7187 and duckdb.Generator.ignorenulls_sql support LAST_VALUE
with IGNORE NULLS inside its parentheses. Keep inner ordering distinct
from the window order after SQL generation and a second parse.
"""
CASES = [("last_value", "k DESC"), ("first_value", "k DESC, tie DESC")]


def probe(case):
    import re
    from sqlglot import parse_one, ParseError

    fn, order = case
    sql = f"SELECT {fn}(v ORDER BY {order} IGNORE NULLS) OVER (ORDER BY t) FROM samples"
    expected = [fn, order.lower().replace(" ", ""), "t"]
    try:
        rendered = parse_one(sql, dialect="duckdb").sql(dialect="duckdb")
        parse_one(rendered, dialect="duckdb")
    except ParseError:
        return "parse error", expected
    compact = re.sub(r"\s+|NULLS\s+LAST", "", rendered, flags=re.I).lower()
    hit = re.search(r"(last_value|first_value)\(vorderby([a-z,]+?)ignorenulls\)over\(orderby(t)(?:asc)?\)", compact)
    return list(hit.groups()) if hit else compact, expected
