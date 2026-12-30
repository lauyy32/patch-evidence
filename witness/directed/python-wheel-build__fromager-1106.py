"""DependencyGraph.remove_dependency must reconsider a common child after
both branches are pruned. Keep its subtree if another version of the
removed package still references it. Check both edge directions."""
CASES = [(False,), (True,)]

def probe(case):
    from fromager.dependency_graph import DependencyGraph, RequirementType, ROOT
    from packaging.requirements import Requirement
    from packaging.version import Version
    graph = DependencyGraph()
    v1, v2 = Version("1.5"), Version("2.0")
    def add(parent, child, pv=v1, cv=v1):
        kind = RequirementType.INSTALL if parent else RequirementType.TOP_LEVEL
        graph.add_dependency(parent, pv if parent else None, kind, Requirement(child), cv)
    add(None, "app")
    for name in ("left", "right"):
        add("app", name)
        add(name, "shared")
    add("shared", "leaf")
    expected = {ROOT: [[], []]}
    if case[0]:
        add(None, "app", cv=v2)
        add("app", "shared", pv=v2)
        expected = {ROOT: [[], ["app==2.0"]],
                    "app==2.0": [[ROOT], ["shared==1.5"]],
                    "shared==1.5": [["app==2.0"], ["leaf==1.5"]],
                    "leaf==1.5": [["shared==1.5"], []]}
    graph.remove_dependency("app", v1)
    def keys(edges):
        return sorted(edge.destination_node.key for edge in edges)
    return {k: [keys(n.parents), keys(n.children)] for k, n in graph.nodes.items()}, expected
