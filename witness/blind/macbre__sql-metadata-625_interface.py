"""Issue 625 requires warning-free equivalent Parser metadata for
bracketed SQL Server references. Compare correlated predicates and multi-column
projections, forcing subquery extraction before or after columns_dict."""
CASES = [(True, "B.[id], B.[code]", "B.[parent_id]"),
         (False, "B.code", "B.[parent_id]")]

def probe(case):
    import logging
    import warnings
    from sql_metadata import Parser
    sub_first, projection, key = case
    query = (f"SELECT A.id, (SELECT {projection} FROM children B WHERE {key}=A.id "
             "FOR XML PATH('row')) AS items FROM parents A")
    def metadata(sql):
        p = Parser(sql)
        if sub_first:
            _ = p.subqueries
        clauses = {k: sorted(v) for k, v in p.columns_dict.items()}
        return [sorted(p.tables), sorted(p.columns), clauses, sorted(p.subqueries)]
    expected = metadata(query.replace("[", "").replace("]", ""))
    messages = []
    class Capture(logging.Handler):
        def emit(self, record):
            messages.append(record.getMessage())
    handler = Capture(logging.WARNING)
    loggers = [logging.getLogger(name) for name in ("sqlglot", "Parser")]
    for logger in loggers:
        logger.addHandler(handler)
    try:
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            observed = metadata(query)
            count = len(messages) + len(seen)
    finally:
        for logger in loggers:
            logger.removeHandler(handler)
    return [observed, count], [expected, 0]
