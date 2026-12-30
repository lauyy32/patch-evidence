"""Issue 3295 requires copy.deepcopy on pyiceberg.expressions.And, Or, Not to retain filter semantics without TypeError. Compare the original AST's public expression rendering and class, including nested filters. No identity constraint."""
CASES = [("and",), ("or",), ("not",), ("not-and",), ("or-and",), ("and-not",), ("multi",)]

def probe(case):
    from copy import deepcopy
    from pyiceberg.expressions import And, Or, Not, EqualTo
    x, y, z = EqualTo("x", 1), EqualTo("y", 2), EqualTo("z", 3)
    expr = {"and": And(x,y), "or": Or(x,y), "not": Not(x),
            "not-and": Not(And(x,y)), "or-and": Or(And(x,y),z),
            "and-not": And(Not(x),y), "multi": And(x,y,z)}[case[0]]
    want = [type(expr).__name__, str(expr)]
    try:
        clone = deepcopy(expr)
    except TypeError:
        return "TypeError", want
    return [type(clone).__name__, str(clone)], want
