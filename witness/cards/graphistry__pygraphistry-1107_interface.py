"""Issue 1107 specifies importable FrontendBinder and empty BoundIR for ordinary parsed queries. Use graphistry.compute.gfql.cypher.parse_cypher with ir.compilation.PlanContext and the default ir.bound_ir.BoundIR. No assumptions about later semantic binding."""
CASES = [("MATCH (n) RETURN n",), ("MATCH (p:Person) RETURN p.name AS name",),
         ("MATCH (p)-[r]->(q) RETURN q",), ("MATCH (n) WHERE n.age > 20 RETURN n",)]

def probe(case):
    from graphistry.compute.gfql.cypher import parse_cypher
    from graphistry.compute.gfql.ir.compilation import PlanContext
    from graphistry.compute.gfql.ir.bound_ir import BoundIR
    try:
        from graphistry.compute.gfql.frontends.cypher.binder import FrontendBinder
    except ModuleNotFoundError as exc:
        if exc.name and "graphistry.compute.gfql.frontends.cypher.binder".startswith(exc.name):
            return "missing binder", "empty BoundIR"
        raise
    ir = FrontendBinder().bind(parse_cypher(case[0]), PlanContext())
    return [isinstance(ir, BoundIR), ir == BoundIR()], [True, True]
