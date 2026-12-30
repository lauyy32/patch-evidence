"""Issue 1277 permits either correct support for each listed projection shape or an explicit rejection pointing to issue 1277. Use graphistry.gfql with a small directed edge fixture following test_lowering.py. Skip shape C, which depends on graph object projection."""
CASES = [("MATCH (a:A)-[:R]->(b:B) WITH a.id AS a_id, b.id AS b_id RETURN a_id, b_id", ["a_id","b_id"], [[1,2],[1,3]]),
         ("MATCH (a)-[r]->(b) RETURN a.id AS a_id, max(b.score) AS max_b", ["a_id","max_b"], [[1,9]]),
         ("MATCH (me:Person)--(you:Person) RETURN me.age AS age, count(you.age) AS cnt", ["age","cnt"], [[20,2],[30,1],[40,1]])]

def probe(case):
    import graphistry
    import pandas as pd
    from graphistry.compute.exceptions import GFQLSyntaxError, GFQLTypeError, GFQLValidationError
    query, fields, expected = case
    nodes = pd.DataFrame({"id":[1,2,3], "age":[20,30,40], "score":[0,5,9], "label__A":[True,False,False],
                          "label__B":[False,True,True], "label__Person":[True,True,True]})
    edges = pd.DataFrame({"s":[1,1],"d":[2,3],"type":["R","R"]})
    g = graphistry.nodes(nodes,"id").edges(edges,"s","d")
    try:
        output = g.gfql(query)
    except (GFQLSyntaxError, GFQLTypeError, GFQLValidationError, NotImplementedError) as exc:
        return "1277" in str(exc), True
    values = sorted(output._nodes[fields].values.tolist())
    return values, expected
