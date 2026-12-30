"""Issue 1107 calls for empty BoundIR even when the AST or plan context
provides useful information. Exercise parse_cypher and the real schema catalog
with projected aliases and with an edge binding, before semantic binding."""
CASES = [("MATCH (p:Person) RETURN p.name AS person", "name"),
         ("MATCH (x)-[r]->(y) RETURN r", "id")]

def probe(case):
    from graphistry.compute.gfql.cypher import parse_cypher
    from graphistry.compute.gfql.ir.compilation import GraphSchemaCatalog, PlanContext
    from graphistry.compute.gfql.ir.bound_ir import BoundIR
    try:
        from graphistry.compute.gfql.frontends.cypher.binder import FrontendBinder
    except ModuleNotFoundError as exc:
        if exc.name and "graphistry.compute.gfql.frontends.cypher.binder".startswith(exc.name):
            return "missing binder", "empty BoundIR"
        raise
    query, column = case
    catalog = GraphSchemaCatalog(node_columns=frozenset({"id", column}), node_id_column="id")
    ctx = PlanContext(catalog=catalog)
    result = FrontendBinder().bind(ast=parse_cypher(query), ctx=ctx)
    return [isinstance(result, BoundIR), result == BoundIR()], [True, True]
