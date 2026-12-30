"""Issue 7457 requires equivalent BigQuery AI.FORECAST SQL with TABLE
and named arguments. Preserve mixed-case literal values and qualified
table names. Protect the neighboring ML.FORECAST form already covered in
test_bigquery.py, since the same FORECAST parser handles both prefixes.
"""
CASES = [
    ("SELECT * FROM AI.FORECAST(TABLE demo.rides, data_col => 'RideCount', timestamp_col => 'Day', horizon => 4)",),
    ("SELECT * FROM ML.FORECAST(MODEL demo.model_a, STRUCT(7 AS horizon))",),
]


def probe(case):
    import re
    from sqlglot import parse_one, ParseError

    def tokens(s):
        parts = re.findall(r"""'[^']*'|"[^"]*"|=>|\w+|[^\s`]""", s)
        return ["literal:" + p[1:-1] if p[0] in "'\"" else p.lower() for p in parts]

    sql, = case
    try:
        rendered = parse_one(sql, dialect="bigquery").sql(dialect="bigquery")
        parse_one(rendered, dialect="bigquery")
    except ParseError:
        return "parse error", tokens(sql)
    return tokens(rendered), tokens(sql)
