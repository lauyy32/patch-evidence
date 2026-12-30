"""Postgres issue requires placeholder parameters to remain unqualified across
sqlfluff.fix with the colon templater. Observe just RHS placeholder and cast.
Do not constrain spacing, keyword case, alias declarations or other formatting."""
CASES = [("mt", "colname", " :: text"), ("m", "a", "::text"),
         ("src", "user_id", " :: int"), ("a", "flag", ":: boolean"),
         ("b", "colname", "")]
def probe(case):
    import re
    from sqlfluff import fix
    from sqlfluff.core import FluffConfig
    cfg = FluffConfig.from_string("[sqlfluff]\ntemplater = placeholder\ndialect = postgres\n[sqlfluff:templater:placeholder]\nparam_style = colon\n")
    alias, name, cast = case
    query = f"with mysel as (select * from mytable {alias}\nwhere {alias}.{name} = :{name}{cast}\n)\nselect * from mysel ms;"
    output = fix(query, config=cfg)
    rhs = re.sub(r"\s+", "", output).lower().partition("=")[2].partition(")")[0]
    return rhs, ":" + name + cast.replace(" ", "")
