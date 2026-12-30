"""The issue's two-solve HeatExchanger must honor the changed Ref temperature without linear dependency. Vary the cold inlet and additive offset, leaving the same phase and pressure constraints."""
CASES = [(40, 5), (35, 5), (40, 4), (37, 6)]

def probe(case):
    from tespy.connections import Ref, Connection
    from tespy.networks import Network
    from tespy.components import Sink, Source, HeatExchanger
    t, offset = case
    nw = Network()
    nw.units.set_defaults(temperature="°C", pressure="bar")
    hx = HeatExchanger("hex")
    c1 = Connection(Source("source1"), "out1", hx, "in1", label="c1")
    c2 = Connection(hx, "out1", Sink("sink1"), "in1", label="c2")
    c3 = Connection(Source("source2"), "out1", hx, "in2", label="c3")
    c4 = Connection(hx, "out2", Sink("sink2"), "in1", label="c4")
    nw.add_conns(c1, c2, c3, c4)
    c1.set_attr(fluid={"water": 1}, td_dew=10, T=70, m=1)
    c2.set_attr(x=0.5)
    c3.set_attr(fluid={"air": 1}, T=t, p=1)
    c4.set_attr(T=Ref(c3, 1, offset))
    hx.set_attr(dp1=0, dp2=0)
    nw.solve("design")
    if not nw.converged:
        return "initial solve failed", "convergence"
    c3.set_attr(T=c4.T.val)
    nw.solve("design")
    if not nw.converged:
        return "second solve failed", "convergence"
    return round(float(c4.T.val), 4), t + 2 * offset
