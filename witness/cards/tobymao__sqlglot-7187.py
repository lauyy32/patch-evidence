"""DuckDB issue requires parse_one to accept LAST_VALUE with an internal ORDER BY
followed by IGNORE NULLS. Vary identifiers and window frames within this grammar.
No assumption about the internal expression classes or transpilation dialect."""
CASES = [
    ("value", "idx", "rows between unbounded preceding and 0 following"),
    ("v", "k", ""),
    ("v", "k desc", "rows between unbounded preceding and current row"),
    ("reading", "t asc", ""),
    ("value", "idx, id", "rows between 1 preceding and current row"),
]
def probe(case):
    from sqlglot import parse_one, ParseError
    val, key, frame = case
    sql = f"select last_value({val} order by {key} ignore nulls) over (order by idx {frame}) from data"
    try:
        parse_one(sql, dialect="duckdb")
    except ParseError:
        return "parse_error", "parsed"
    return "parsed", "parsed"
