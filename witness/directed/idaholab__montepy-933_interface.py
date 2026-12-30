"""Issue 933 resets detached cells to None and attached cells to universe 0.
Cell.not_truncated in montepy/cell.py permits True only for a nonzero universe.
Read it after resetting a marked cell and then check a second reset.
"""
CASES = [(False, "delete"), (True, "assign")]

def probe(case):
    import montepy
    attached, action = case
    cell = montepy.Cell(number=7)
    universe = montepy.Universe(3)
    if attached:
        problem = montepy.MCNP_Problem("test")
        problem.universes.append(universe)
        problem.cells.append(cell)
    cell.universe = universe
    cell.not_truncated = True
    want = [0 if attached else None, False]
    try:
        if action == "delete":
            del cell.universe
            cell.universe = None
        else:
            cell.universe = None
            del cell.universe
        number = None if cell.universe is None else cell.universe.number
        return [number, cell.not_truncated], want
    except (TypeError, AttributeError) as exc:
        return type(exc).__name__, want
