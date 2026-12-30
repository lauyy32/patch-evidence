"""Issue exempts exact top-level pins only. Exercise resolver.resolve with its public req_type and a fixed clock. Replace only the external PyPI client's project page with one recent sdist. No actual package download or installation."""
CASES = [
    ("TOP_LEVEL", "==1.0", 1, "1.0"),
    ("INSTALL", "==1.0", 1, "blocked"),
    ("TOP_LEVEL", ">=1.0", 1, "blocked"),
    ("INSTALL", "==1.0", 12, "1.0"),
]

def probe(case):
    import datetime as dt
    from types import SimpleNamespace
    from unittest.mock import patch
    from packaging.requirements import Requirement
    from resolvelib.resolvers import ResolverException
    import pypi_simple
    from fromager.resolver import resolve, PYPI_SERVER_URL
    from fromager.candidate import Cooldown
    from fromager.constraints import Constraints
    from fromager.requirements_file import RequirementType
    kind, spec, age, want = case
    now = dt.datetime(2026, 4, 20, tzinfo=dt.UTC)
    name = "localfixture" + kind.lower().replace("_", "") + str(age) + ("range" if ">" in spec else "pin")
    filename = name + "-1.0.tar.gz"
    package = SimpleNamespace(filename=filename, project=name, version="1.0", package_type="sdist",
                              is_yanked=False, requires_python=None, has_metadata=False,
                              url="https://example.invalid/" + filename, upload_time=now - dt.timedelta(days=age))
    page = SimpleNamespace(status=None, packages=[package])
    ctx = SimpleNamespace(cooldown=Cooldown(min_age=dt.timedelta(days=7), bootstrap_time=now),
                          max_release_age=None, constraints=Constraints(),
                          package_build_info=lambda req: SimpleNamespace(resolver_min_release_age=None))
    with patch.object(pypi_simple.PyPISimple, "get_project_page", return_value=page):
        try:
            _, version = resolve(ctx=ctx, req=Requirement(name + spec),
                                 sdist_server_url=PYPI_SERVER_URL, req_type=RequirementType[kind])
        except ResolverException as err:
            if "cooldown" not in str(err):
                raise
            return "blocked", want
    return str(version), want
