"""Use the old state_props callable on two qubits with known product and Bell
answers specified by the issue. Accept 0.001 numerical error. Unsupported variants
and uparrow alpha below one half must raise ValueError. No solver assumptions."""
CASES = [
    ("bell", 2.0, "uparrow", -1),
    ("mixed", 0.5, "uparrow", 1),
    ("pure", 1.0, "uparrow", 0),
    ("bell", 1.0, "downarrow", -1),
    ("bell", 0.5, "uparrow", -1),
    ("pure", 0.25, "uparrow", "ValueError"),
    ("mixed", 2.0, "unknown", "ValueError"),
    ("mixed", 2.0, "uparrow", 1),
]
def probe(case):
    import numpy as np
    from toqito.state_props.sandwiched_renyi_conditional_entropy import sandwiched_renyi_conditional_entropy
    name, alpha, variant, expected = case
    psi = np.array([1., 0., 0., 1.])
    states = {"bell": np.outer(psi, psi)/2, "mixed": np.eye(4)/4, "pure": np.diag([1., 0., 0., 0.])}
    try:
        y = float(sandwiched_renyi_conditional_entropy(states[name], alpha, dim=2, variant=variant))
    except ValueError:
        return "ValueError", expected
    if expected == "ValueError":
        return "returned", expected
    return bool(abs(y-expected) <= 0.001), True
