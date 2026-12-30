"""Issue 1117 expects one upstream call after one input change across several pipe consumers. Use param.rx and .rx.value from param/reactive.py and tests/testreactive.py. Ignore initialization cost. All consumers read a distinct output."""
CASES = [(4, 0), (2, 1), (3, 2), (6, 1), (1, 0)]

def probe(case):
    from param import rx
    count, index = case
    calls = []
    def compute(a, b, c):
        calls.append([a,b,c])
        return {i:a + b + c + i for i in range(count)}
    inputs = [rx(2), rx(3), rx(4)]
    shared = rx(compute)(*inputs)
    pipes = [shared.rx.pipe(lambda data, i=i: data[i]) for i in range(count)]
    for p in pipes:
        p.rx.value
    calls.clear()
    inputs[index].rx.value = 10
    values = [p.rx.value for p in pipes]
    updated = [2,3,4]
    updated[index] = 10
    return [calls, values], [[updated], [sum(updated)+i for i in range(count)]]
