"""Issue names three BigQuery AI scalar calls. Inspect the function after the
optional Dot, allowing either qualified or direct typed AST nodes. Require typed
function handling and preservation of the documented literal calls in BigQuery."""
CASES = [
    ('AI.EMBED("hello")',),
    ('AI.SIMILARITY("a", "b")',),
    ('AI.GENERATE("Write a haiku")',),
    ('AI.SIMILARITY("red", "green")',),
    ('AI.EMBED("hello world")',),
]
def probe(case):
    from sqlglot import parse_one, exp, ParseError
    sql = "SELECT " + case[0]
    def normalize(s):
        return s.replace('"', "'").replace(", ", ",")
    try:
        expr = parse_one(sql, dialect="bigquery")
        node = expr.expressions[0]
        fn = node.expression if isinstance(node, exp.Dot) else node
        typed = isinstance(fn, exp.Func) and not isinstance(fn, exp.Anonymous)
        return [typed, normalize(expr.sql(dialect="bigquery"))], [True, normalize(sql)]
    except ParseError:
        return ["parse_error"], [True, normalize(sql)]
