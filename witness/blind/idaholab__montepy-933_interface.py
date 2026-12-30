"""Issue 933 resets Cell.universe to zero inside an MCNP_Problem and to
None outside it. Use test_universe.py's collection API and check both reset
routes still work after reassignment, including a registered universe zero."""
CASES = [(True, "delete", 0), (False, "none", None)]

def probe(case):
    import montepy
    attached, first, default = case
    cell = montepy.Cell(number=1)
    other = montepy.Universe(7)
    if attached:
        problem = montepy.MCNP_Problem("test")
        if not any(u.number == 0 for u in problem.universes):
            problem.universes.append(montepy.Universe(0))
        problem.universes.append(other)
        problem.cells.append(cell)
    def current():
        return None if cell.universe is None else cell.universe.number
    observed = []
    expected = [default, 7, default]
    cell.universe = other
    try:
        if first == "delete":
            del cell.universe
        else:
            cell.universe = None
        observed.append(current())
        cell.universe = other
        observed.append(current())
        if first == "delete":
            cell.universe = None
        else:
            del cell.universe
        observed.append(current())
    except (TypeError, AttributeError) as exc:
        return type(exc).__name__, expected
    return observed, expected
