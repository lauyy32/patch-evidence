"""build.check_dependency must verify the Git revision as well as the
repository, per the direct requirement in the issue. Supply isolated
installed distribution metadata with a known requested revision."""
CASES = [("24.1", True), ("24.2", False)]

def probe(case):
    import build
    from packaging.requirements import Requirement
    from types import SimpleNamespace
    from unittest.mock import patch
    revision, unmet = case
    repo = "https://example.invalid/lib.git"
    vcs = SimpleNamespace(vcs="git", requested_revision="24.2", commit_id="b" * 40)
    origin = SimpleNamespace(url=repo, vcs_info=vcs)
    dist = SimpleNamespace(origin=origin, requires=[], version="24.2")
    req = f"samplelib @ git+{repo}@{revision}"
    with patch("importlib.metadata.distribution", return_value=dist):
        rows = [list(row) for row in build.check_dependency(req)]
    return rows, [[str(Requirement(req))]] if unmet else []
