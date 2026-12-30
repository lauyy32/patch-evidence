"""Issue 3295 requests deepcopy of composite filters in a config. In
pyiceberg.expressions, SetPredicate.literals is a mutable set. Check that
changing a copied filter leaves the original intact, including inside Not.
"""
CASES = [("and",), ("not-or",)]

def probe(case):
    from copy import deepcopy
    from pyiceberg.expressions import And, Or, Not, In, EqualTo
    choice = In("id", [2, 4, 6])
    flag = EqualTo("flag", 1)
    plain = case[0] == "and"
    expr = And(choice, flag) if plain else Not(Or(flag, choice))
    want = [True, [2, 4, 6], []]
    try:
        clone = deepcopy({"filters": [expr]})["filters"][0]
    except TypeError:
        return "TypeError", want
    same = clone == expr
    copied = clone.left if plain else clone.child.right
    copied.literals.clear()
    return [same, sorted(v.value for v in choice.literals),
            sorted(v.value for v in copied.literals)], want
