"""Issue 625 requires quiet and equivalent FOR XML PATH metadata.
Parser.output_columns triggers ColumnExtractor rendering for unaliased projections.
Compare multi-column subqueries with and without a result alias, ignoring SQL spelling.
"""
CASES = [("", "row"), (" AS xml_data", "")]

def probe(case):
    import logging
    import warnings
    from sql_metadata import Parser
    alias, path = case
    def collect(ref):
        query = (f"SELECT A.id, (SELECT B.{ref}, B.amount FROM entries B "
                 f"WHERE B.owner_id=A.id FOR XML PATH('{path}')){alias} FROM owners A")
        p = Parser(query)
        return [len(p.output_columns), sorted(p.tables), sorted(p.columns)]
    logs = []
    class Capture(logging.Handler):
        def emit(self, record):
            logs.append(record.levelname)
    logger = logging.getLogger("sqlglot")
    handler = Capture(logging.WARNING)
    logger.addHandler(handler)
    try:
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            actual = collect("[id]")
            count = len(logs) + len(seen)
            want = collect("id")
    finally:
        logger.removeHandler(handler)
    return [actual, count], [want, 0]
