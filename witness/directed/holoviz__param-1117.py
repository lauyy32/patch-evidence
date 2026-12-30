"""Issue 1117 requires one call per input change for shared object results.
Use param/reactive.py attribute access and rx.pipe together to distinguish a
shared value from a shared pending accessor. Also test two successive changes.
"""
CASES = [(True, [5]), (False, [8, 2])]

def probe(case):
    from types import SimpleNamespace
    import param
    use_attr, updates = case
    calls = []
    class Inputs(param.Parameterized):
        a = param.Integer(2)
        b = param.Integer(3)
    obj = Inputs()
    def compute(a, b):
        calls.append([a, b])
        return SimpleNamespace(total=a+b, product=a*b)
    shared = param.rx(compute)(obj.param.a, obj.param.b)
    first = (shared.total.rx.pipe(lambda v: v+1) if use_attr
             else shared.rx.pipe(lambda d: d.total+1))
    second = shared.rx.pipe(lambda d: d.product)
    _ = first.rx.value, second.rx.value
    actual, want = [], []
    for x in updates:
        calls.clear()
        obj.a = x
        values = [second.rx.value, first.rx.value]
        actual.append([list(calls), values])
        want.append([[[x, 3]], [x*3, x+4]])
    return actual, want
