"""DependencyGraph.remove_dependency must recursively prune orphans and retain shared nodes with valid parent edges. Use acyclic install chains, optionally rooted at another depth as well."""
CASES = [(1, 0), (3, 0), (2, 1), (3, 2), (3, 3), (0, 0)]

def probe(case):
    from fromager.dependency_graph import DependencyGraph, RequirementType, ROOT
    from packaging.version import Version
    from packaging.requirements import Requirement
    depth, shared = case
    g = DependencyGraph()
    v = Version("1.5")
    chain = ["tomli", "flit-core", "packaging", "wheel"][:depth + 1]
    def edge(parent, child):
        kind = RequirementType.INSTALL if parent else RequirementType.TOP_LEVEL
        g.add_dependency(parent, v if parent else None, kind, Requirement(child), v)
    edge(None, chain[0])
    for parent, child in zip(chain, chain[1:]):
        edge(parent, child)
    if shared:
        edge(None, chain[shared])
    g.remove_dependency(chain[0], v)
    actual = {k: sorted(e.destination_node.key for e in node.parents) for k, node in g.nodes.items() if k != ROOT}
    expected = {}
    if shared:
        parent = ROOT
        for child in chain[shared:]:
            key = child + "==1.5"
            expected[key] = [parent]
            parent = key
    return actual, expected
