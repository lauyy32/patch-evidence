"""RegressionTestDictType should allow scalar indexed leaves under a custom protocol. Follow the indexed scalar example in reframe/core/pipeline.py. The issue omits the type keyword, so accept the public constructor's unique added type parameter. Check ordinary indexed lookup only."""
CASES = [("xyz", 1), (42, 1), ("abc", 2), (1.5, 2)]

def probe(case):
    from inspect import signature
    from reframe.core.pipeline import RegressionTestDict, RegressionTestDictType
    value, depth = case
    keys = [k for k in signature(RegressionTestDict).parameters if k not in ("user_dict", "protocol") and ("type" in k or "typ" in k)]
    if not keys:
        return "no declared type", "custom leaf type"
    if len(keys) != 1:
        raise RuntimeError("ambiguous public leaf-type argument")
    ctor = RegressionTestDictType(protocol="custom", **{keys[0]: type(value)})
    data = {"$index": ("n",), 8: value} if depth == 1 else {"$index": ("n", "mode"), 8: {"foo": value}}
    try:
        table = ctor(data)
    except TypeError:
        return "rejected scalar", "accepted scalar"
    return table[8] if depth == 1 else table[8]["foo"], value
