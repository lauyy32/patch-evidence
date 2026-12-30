"""Issue 1107 requires both binder entry points to import and yield empty IR.
Import binder first to expose frontend import cycles. Exercise the UNION and
ordinary branches of gfql.cypher.lowering.compile_cypher_query after binding.
"""
CASES = [("MATCH (a) RETURN a UNION MATCH (a) RETURN a", True),
         ("MATCH (p:Person) RETURN p", False)]

def probe(case):
    path = "graphistry.compute.gfql.frontends.cypher.binder"
    try:
        from graphistry.compute.gfql.frontends.cypher.binder import bind, FrontendBinder
    except ImportError as exc:
        if exc.name and (path.startswith(exc.name) or exc.name.startswith("graphistry.compute.gfql.")):
            return "import failed", "imported"
        raise
    from graphistry.compute.gfql.cypher import parse_cypher, compile_cypher_query
    from graphistry.compute.gfql.cypher import CompiledCypherQuery, CompiledCypherUnionQuery
    from graphistry.compute.gfql.ir.compilation import PlanContext
    from graphistry.compute.gfql.ir.bound_ir import BoundIR
    text, union = case
    query = parse_cypher(text)
    fn = bind if union else FrontendBinder().bind
    ir = fn(ast=query, ctx=PlanContext())
    result = compile_cypher_query(query)
    ok = (isinstance(result, CompiledCypherUnionQuery) and len(result.branches) == 2
          if union else isinstance(result, CompiledCypherQuery))
    return [isinstance(ir, BoundIR), ir == BoundIR(), ok], [True, True, True]
