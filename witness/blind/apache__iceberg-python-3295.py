"""Issue 3295 describes deepcopy of filters embedded in configuration.
Use expression equality from pyiceberg.expressions on a shared nested filter
and a variadic Or inside Not, without imposing object identity."""
CASES = [("shared",), ("variadic",)]

def probe(case):
    from copy import deepcopy
    from pyiceberg.expressions import And, Or, Not, EqualTo
    x, y, z = (EqualTo(k, i) for i, k in enumerate("xyz"))
    part = Or(x, Not(y))
    filters = [And(part, z), part, Not(part)] if case[0] == "shared" else [Not(Or(x, y, z))]
    config = {"filters": filters}
    try:
        duplicate = deepcopy(config)
    except TypeError:
        return "TypeError", "equivalent"
    return duplicate == config, True
