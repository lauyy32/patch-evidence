"""build._util.check_dependency yields unmet requirements. A direct URL
to a distinct source is not satisfied by the installed packaging wheel.
The URL is a requirement string only, never fetched. Skip a false marker."""
CASES=[("packaging @ git+https://example.invalid/pkg.git@24.1",True),
       ("packaging @ https://example.invalid/packaging-0.1.tar.gz",True),
       ("packaging @ https://example.invalid/p.zip ; python_version < '2'",False),
       ("packaging>=0",False),("packaging<0",True)]
def probe(case):
    import build
    from packaging.requirements import Requirement
    import importlib.metadata
    importlib.metadata.version("packaging")
    req,unmet=case
    found=[list(row) for row in build.check_dependency(req)]
    return found,([[str(Requirement(req))]] if unmet else [])
