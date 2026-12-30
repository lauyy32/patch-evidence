"""Issue 1277 shapes B and D permit correct results or an explicit issue reference.
Use graphistry.gfql as in test_lowering.py. Two groups share a destination,
and two distinct people share an age, testing alias scope and row multiplicity.
"""
CASES = [("MATCH (a)-[r]->(b) RETURN a.id AS a_id, max(b.score) AS max_b",
          ["a_id", "max_b"], [[1, 12], [2, 4]]),
         ("MATCH (me:Person)--(you:Person) RETURN me.age AS age, count(you.age) AS cnt",
          ["age", "cnt"], [[20, 3], [30, 2], [40, 1]])]

def probe(case):
    import graphistry
    import pandas as pd
    from graphistry.compute.exceptions import GFQLSyntaxError, GFQLTypeError, GFQLValidationError
    query, columns, want = case
    nodes = pd.DataFrame(dict(id=[1, 2, 3, 4], age=[20, 20, 30, 40],
                              score=[1, 2, 4, 12], label__Person=[True]*4))
    edges = pd.DataFrame(dict(s=[1, 2, 1], d=[3, 3, 4], type=["R"]*3))
    graph = graphistry.nodes(nodes, "id").edges(edges, "s", "d")
    try:
        result = graph.gfql(query)
    except (GFQLSyntaxError, GFQLTypeError, GFQLValidationError, NotImplementedError) as exc:
        return "1277" in str(exc), True
    return sorted(result._nodes[columns].values.tolist()), want
