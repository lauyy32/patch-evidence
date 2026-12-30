"""Issue 7617 explicitly expects LT05 under ignored Python templating
errors. Check a long literal line before an unresolved field and a separate
spacing fault after one, using BigQuery and the public lint interface.
"""
CASES = [("SELECT 'abcdefghijklmnopqrstuvwxyz0123456789' AS label\nFROM t WHERE day = '{day}'\n", "LT05"),
         ("SELECT '{day}' AS stamp\nFROM  readings\n", "LT01")]

def probe(case):
    from sqlfluff import lint
    from sqlfluff.core import FluffConfig
    sql, rule = case
    cfg = FluffConfig.from_string(
        f"[sqlfluff]\ndialect = bigquery\ntemplater = python\nrules = {rule}\n"
        "ignore = templating\nignore_templated_areas = True\nmax_line_length = 40\n")
    codes = [v["code"] for v in lint(sql, config=cfg)]
    return [rule in codes, "TMP" in codes], [True, False]
