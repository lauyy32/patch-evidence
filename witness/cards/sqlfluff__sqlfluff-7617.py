"""Ignore templating in the Python templater should retain BigQuery lint
diagnostics outside unresolved substitutions. Check independent violations through
sqlfluff.lint. Do not require successful rendering of unbound variables."""
CASES = [
    ("SELECT\n  a\nFROM\n  stuff\n WHERE dt > '{start_date}'\n", "LT02"),
    ("SELECT  a FROM t WHERE dt = '{start_date}'\n", "LT01"),
    ("SELECT x,y FROM tab WHERE id = '{some_id}'\n", "LT01"),
    ("SELECT a FROM t WHERE d = '{end_date}'", "LT12"),
    ("SELECT   a AS b FROM t WHERE d = '{first}' AND c = '{second}'\n", "LT01"),
]
def probe(case):
    from sqlfluff import lint
    from sqlfluff.core import FluffConfig
    sql, rule = case
    cfg = FluffConfig.from_string("[sqlfluff]\ntemplater = python\nignore = templating\ndialect = bigquery\nignore_templated_areas = True\n[sqlfluff:indentation]\ntab_space_size = 2\n")
    codes = {v["code"] for v in lint(sql, config=cfg)}
    return [rule in codes, "TMP" in codes], [True, False]
