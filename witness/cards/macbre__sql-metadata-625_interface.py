"""Issue 625 requires bracketed and bare identifiers in SQL Server FOR XML PATH subqueries to give equivalent metadata without warnings. Compare Parser.tables and columns, capturing sqlglot warnings only during bracketed processing. No database execution."""
CASES = [("id","B",""), ("item_id","B","item"), ("name","child",""), ("code","q","row")]

def probe(case):
    from sql_metadata import Parser
    import logging
    import warnings
    col, alias, path = case
    def collect(ref):
        sql = f"SELECT A.id, (SELECT {alias}.{ref} FROM children {alias} WHERE {alias}.parent_id=A.id FOR XML PATH('{path}')) AS items FROM parents A"
        p = Parser(sql)
        return [sorted(p.tables), sorted(p.columns)]
    want = collect(col)
    messages = []
    class Capture(logging.Handler):
        def emit(self, record):
            messages.append(record.getMessage())
    handler = Capture(logging.WARNING)
    logger = logging.getLogger("sqlglot")
    logger.addHandler(handler)
    try:
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            actual = collect(f"[{col}]")
            count = len(seen) + len(messages)
    finally:
        logger.removeHandler(handler)
    return [actual, count], [want, 0]
