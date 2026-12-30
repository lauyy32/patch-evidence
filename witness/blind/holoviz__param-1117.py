"""Issue 1117 expects one compute per changed Parameter across rx.pipe
consumers. Use the issue's Parameterized pattern and param.reactive.value,
checking fresh results on consecutive updates with varying read order."""
CASES = [("a", [5, 1]), ("b", [7, 8])]

def probe(case):
    import param
    field, changes = case
    class Inputs(param.Parameterized):
        a = param.Integer(default=1)
        b = param.Integer(default=2)
    model = Inputs()
    calls = []
    def compute(a, b):
        calls.append([a,b])
        return {"sum":a+b, "product":a*b, "diff":a-b}
    shared = param.rx(compute)(model.param.a, model.param.b)
    pipes = [shared.rx.pipe(lambda result, k=k: result[k]) for k in ("sum","product","diff")]
    for p in pipes:
        p.rx.value
    calls.clear()
    observed, expected = [], []
    for value in changes:
        setattr(model, field, value)
        a, b = model.a, model.b
        pipes.reverse()
        values = [p.rx.value for p in pipes]
        observed.append([calls.copy(), values])
        wanted = [a+b, a*b, a-b]
        expected.append([[[a,b]], wanted[::-1] if len(expected) == 0 else wanted])
        calls.clear()
    return observed, expected
