"""DependencyGraph.remove_dependency must prune children losing their
last parent and clear stale reverse edges. In a diamond both parents
of a shared node disappear in one operation. A second version of the
removed package can independently keep that node and its child alive."""
CASES = [(False,), (True,)]

def probe(case):
    from fromager.dependency_graph import DependencyGraph, RequirementType, ROOT
    from packaging.version import Version
    from packaging.requirements import Requirement
    g = DependencyGraph()
    one, two = Version("1.0"), Version("2.0")
    top, install = RequirementType.TOP_LEVEL, RequirementType.INSTALL
    g.add_dependency(None, None, top, Requirement("app"), one)
    for branch in ("left", "right"):
        g.add_dependency("app", one, install, Requirement(branch), one)
        g.add_dependency(branch, one, install, Requirement("common"), one)
    g.add_dependency("common", one, install, Requirement("leaf"), one)
    want = {ROOT: [[], []]}
    if case[0]:
        g.add_dependency(None, None, top, Requirement("app"), two)
        g.add_dependency("app", two, install, Requirement("common"), one)
        want = {ROOT: [[], ["app==2.0"]],
                "app==2.0": [[ROOT], ["common==1.0"]],
                "common==1.0": [["app==2.0"], ["leaf==1.0"]],
                "leaf==1.0": [["common==1.0"], []]}
    g.remove_dependency("app", one)
    def keys(edges):
        return sorted(edge.destination_node.key for edge in edges)
    return {k: [keys(n.parents), keys(n.children)] for k, n in g.nodes.items()}, want
