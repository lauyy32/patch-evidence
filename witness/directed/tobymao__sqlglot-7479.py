"""Issue 7479 requires typed BigQuery AI scalars and compatible SQL.
Check lowercase qualification and two calls in one projection list,
including a binary function. Inspect public expressions after a round trip
without prescribing concrete class names or a particular Dot layout.
"""
CASES = [("SELECT ai.similarity('blue', 'red')",),
         ("SELECT AI.GENERATE('short'), AI.EMBED('long')",)]


def probe(case):
    import re
    from sqlglot import exp, parse_one, ParseError

    def normalize(s):
        return re.sub(r"\s+", "", s).lower().replace('"', "'")

    def typed(tree):
        nodes = [n.expression if isinstance(n, exp.Dot) else n for n in tree.expressions]
        return [isinstance(n, exp.Func) and not isinstance(n, exp.Anonymous) for n in nodes]

    sql, = case
    target = [True] * (2 if "EMBED" in sql else 1)
    expected = [target, normalize(sql), target]
    try:
        tree = parse_one(sql, dialect="bigquery")
        out = tree.sql(dialect="bigquery")
        new = parse_one(out, dialect="bigquery")
    except ParseError:
        return "parse error", expected
    return [typed(tree), normalize(out), typed(new)], expected
