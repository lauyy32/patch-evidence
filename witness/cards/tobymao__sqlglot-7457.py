"""BigQuery AI.FORECAST issue requests TABLE plus the three named arguments and a
round trip through parse_one/Expr.sql. Use simple identifiers and positive horizons.
Ignore lexical quoting and case but keep token order and all argument values."""
CASES = [
    ("citibike_trips", "num_trips", "date", 30),
    ("series", "value", "ts", 1),
    ("finance", "income", "stamp", 7),
    ("traffic", "cars", "dt", 12),
]
def probe(case):
    from sqlglot import parse_one, ParseError
    import re
    table, col, stamp, n = case
    sql = f'SELECT * FROM AI.FORECAST(TABLE {table}, data_col => "{col}", timestamp_col => "{stamp}", horizon => {n})'
    def normalize(s):
        return re.sub(r"""[\s'"\x60]""", "", s).lower()
    try:
        new = parse_one(sql, dialect="bigquery").sql(dialect="bigquery")
        parse_one(new, dialect="bigquery")
    except ParseError:
        return "parse_error", normalize(sql)
    return normalize(new), normalize(sql)
