"""DuckDB LAST_VALUE must parse IGNORE NULLS after the argument ordering.
Parser._parse_ordered accepts NULLS FIRST separately. Check that the two NULLS
clauses coexist and that IGNORE does not leak to a neighboring window. Use
the public expression tree only, without requiring a particular SQL rendering.
"""
CASES = [
    ("last_value(v order by k desc nulls first ignore nulls) over (order by t)",
     [(["k"], ["t"], 1)]),
    ("last_value(v order by k, id ignore nulls) over (partition by g order by t), "
     "last_value(w order by j) over (order by u)",
     [(["k", "id"], ["t"], 1), (["j"], ["u"], 0)]),
]

def probe(case):
    from sqlglot import ParseError, exp, parse_one

    projection, expected = case
    want = [list(item) for item in expected]
    try:
        query = parse_one("select " + projection + " from data", dialect="duckdb")
    except ParseError:
        return "parse_error", want
    actual = []
    for window in query.expressions:
        inner = [key.name for key in window.this.find_all(exp.Ordered)]
        outer = [key.name for key in window.args["order"].expressions]
        actual.append([inner, outer, len(list(window.find_all(exp.IgnoreNulls)))])
    return actual, want
