"""Issue 7617 expects lint diagnostics and no template or parse failures
for an unresolved Python field in a BigQuery BETWEEN clause. Compare
raw-brace fallback with quoted text where indentation is independent.
"""
CASES = [("SELECT  a FROM stuff WHERE a BETWEEN 0 AND {target_period}\n", "LT01"),
         ("SELECT a FROM stuff\n WHERE dt = '{calendar.start}'\n", "LT02")]


def probe(case):
    from sqlfluff import lint
    from sqlfluff.core import FluffConfig

    sql, rule = case
    cfg = FluffConfig.from_string(
        "[sqlfluff]\ntemplater = python\nignore = templating\ndialect = bigquery\n"
        "ignore_templated_areas = True\n[sqlfluff:indentation]\ntab_space_size = 2\n"
    )
    codes = {v["code"] for v in lint(sql, config=cfg)}
    return sorted(codes & {rule, "TMP", "PRS", "LXR"}), [rule]
