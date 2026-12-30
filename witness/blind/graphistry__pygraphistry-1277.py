"""Issue 1277 allows supported projections or a rejection citing 1277.
Use gfql on two source groups so shape B must compute independent maxima,
and shape A must filter by labels and relationship before projecting pairs."""
CASES = [
    ("MATCH (a)-[r]->(b) RETURN a.id AS a_id, max(b.score) AS max_b",
     ["a_id","max_b"], [[1,8],[2,12]]),
    ("MATCH (a:A)-[:R]->(b:B) WITH a.id AS a_id, b.id AS b_id RETURN a_id, b_id",
     ["a_id","b_id"], [[1,3],[1,4],[2,4]]),
]

def probe(case):
    import re
    import graphistry
    import pandas as pd
    from graphistry.compute.exceptions import GFQLValidationError
    query, columns, expected = case
    nodes = pd.DataFrame({"id":[1,2,3,4,5], "score":[0,0,8,6,12],
                          "label__A":[True,True,False,False,False],
                          "label__B":[False,False,True,True,True]})
    edges = pd.DataFrame({"s":[1,1,2,2], "d":[3,4,4,5], "type":["R","R","R","S"]})
    graph = graphistry.nodes(nodes,"id").edges(edges,"s","d")
    try:
        result = graph.gfql(query)
    except (GFQLValidationError, NotImplementedError) as exc:
        return re.search(r"\b1277\b", str(exc)) is not None, True
    rows = result._nodes
    if not set(columns).issubset(rows.columns):
        return "missing projection", expected
    return sorted(rows[columns].values.tolist()), expected
