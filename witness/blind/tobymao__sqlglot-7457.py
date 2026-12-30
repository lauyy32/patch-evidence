"""AI.FORECAST must preserve TABLE and the named values on a BigQuery round trip.
The BigQuery dialect tests use qualified and backtick-quoted TABLE arguments in
other TVFs. Exercise qualification, then a quoted path with reordered arguments.
Ignore argument order and quoting while keeping string literals distinct.
"""
CASES = [
    ("analytics.rides", "data_col => 'Count', timestamp_col => 'dt', horizon => 9"),
    ("`analytics.hourly`", "horizon => 2, timestamp_col => 'Hour', data_col => 'load'"),
]

def probe(case):
    from sqlglot import ParseError, parse_one, tokenize
    from sqlglot.tokens import TokenType

    table, args = case
    sql = f"SELECT * FROM AI.FORECAST(TABLE {table}, {args})"

    def signature(query):
        fields = [""]
        for token in tokenize(query, dialect="bigquery"):
            if token.text == ",":
                fields.append("")
            elif token.token_type == TokenType.STRING:
                fields[-1] += repr(token.text)
            elif token.text != ")":
                fields[-1] += token.text.lower()
        return [fields[0], sorted(fields[1:])]

    try:
        output = parse_one(sql, dialect="bigquery").sql(dialect="bigquery")
        parse_one(output, dialect="bigquery")
    except ParseError:
        return "parse_error", signature(sql)
    return signature(output), signature(sql)
