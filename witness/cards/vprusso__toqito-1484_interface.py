"""The issue specifies toqito.rand.random_linearly_independent_vectors and
the existing matrix_props independence predicate. Fixed seed, shape and column
rank only. No requirement for a particular random sequence."""
CASES = [(2, 3, True), (1, 1, True), (3, 3, False), (2, 4, False), (3, 2, True), (2, 1, False)]
def probe(case):
    import numpy as np
    from toqito.matrix_props import is_linearly_independent
    n, dim, real = case
    want = "ValueError" if n > dim else [[dim, n], True, True]
    try:
        from toqito.rand.random_linearly_independent_vectors import random_linearly_independent_vectors
    except ModuleNotFoundError as e:
        if e.name != "toqito.rand.random_linearly_independent_vectors":
            raise
        return "no_api", want
    try:
        a = random_linearly_independent_vectors(n, dim, is_real=real, seed=37)
    except ValueError:
        return "ValueError", want
    if not isinstance(a, np.ndarray) or a.ndim != 2:
        return "not_matrix", want
    return [list(a.shape), bool(is_linearly_independent(list(a.T))), bool(np.isrealobj(a) == real)], want
