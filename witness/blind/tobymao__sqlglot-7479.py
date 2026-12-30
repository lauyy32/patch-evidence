"""The BigQuery AI scalar issue asks for typed calls with compatible SQL.
Exercise the issue's scalar forms under SELECT aliases and beside a qualified
user function. Check only the AI nodes' typing, and preserve all literal values
and namespaces on round trip without prescribing class names.
"""
CASES = [
    ("AI.EMBED('City') AS vec, AI.GENERATE('Name a city') AS answer", 2),
    ("AI.SIMILARITY('A', 'a') AS score, custom.similarity('X', 'Y') AS other", 1),
]

def probe(case):
    from sqlglot import ParseError, exp, parse_one, tokenize
    from sqlglot.tokens import TokenType

    projection, ai_count = case
    sql = "SELECT " + projection

    def tokens(query):
        return [repr(t.text) if t.token_type == TokenType.STRING else t.text.lower()
                for t in tokenize(query, dialect="bigquery")]

    expected = [[True] * ai_count, tokens(sql)]
    try:
        tree = parse_one(sql, dialect="bigquery")
        rendered = tree.sql(dialect="bigquery")
        parse_one(rendered, dialect="bigquery")
    except ParseError:
        return "parse_error", expected

    typed = []
    for column in tree.expressions[:ai_count]:
        node = column.unalias()
        fn = node.expression if isinstance(node, exp.Dot) else node
        typed.append(isinstance(fn, exp.Func) and not isinstance(fn, exp.Anonymous))
    return [typed, tokens(rendered)], expected
