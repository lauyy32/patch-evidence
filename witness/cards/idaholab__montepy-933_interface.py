"""Issue 933 specifies clearing and deletion for montepy.cell.Cell.universe. Detached cells become None, cells in a problem revert to number 0. Attach via MCNP_Problem.cells.append following tests/test_universe.py."""
CASES = [(False, "none", True), (False,"del",True), (False,"none",False), (False,"del",False),
         (True,"none",True), (True,"del",True)]

def probe(case):
    import montepy
    attached, action, initial = case
    c = montepy.Cell(number=1)
    u = montepy.Universe(6)
    if attached:
        problem = montepy.MCNP_Problem("test")
        problem.universes.append(u)
        problem.cells.append(c)
    if initial:
        c.universe = u
    want = 0 if attached else None
    try:
        if action == "none":
            c.universe = None
        else:
            del c.universe
    except (TypeError, AttributeError) as e:
        return type(e).__name__, want
    return None if c.universe is None else c.universe.number, want
