"""Issue 7615 uses PostgreSQL colon placeholders with postfix casts.
Exercise sqlfluff.fix with multiple independently named parameters and
with the same parameter used twice. Ignore formatting around casts.
"""
CASES = [("minimum", "maximum", "int"), ("key_id", "key_id", "text")]

def probe(case):
    import re
    from sqlfluff import fix
    from sqlfluff.core import FluffConfig
    cfg = FluffConfig.from_string("[sqlfluff]\ntemplater = placeholder\ndialect = postgres\n[sqlfluff:templater:placeholder]\nparam_style = colon\n")
    low, high, kind = case
    query = (f"select s.item from stock as s where s.item >= :{low} :: {kind} "
             f"and s.item <= :{high}::{kind};")
    output = fix(query, config=cfg)
    parts = re.split(r"\bwhere\b|\band\b", output, flags=re.I)[1:]
    rhs = [re.sub(r"\s+", "", p.partition("=")[2]).rstrip(";").lower() for p in parts]
    return rhs, [f":{low}::{kind}", f":{high}::{kind}"]
