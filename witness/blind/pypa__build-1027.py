"""The issue suggests comparing the installed PEP 610 origin with
the URL. Supply real temporary metadata to build._util.check_dependency
and distinguish a new source from the same archive URL, at equal name
and version. No downloads or assumptions about VCS revisions."""
CASES = [("other", True), ("original", False)]

def probe(case):
    import build
    import json
    import sys
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from packaging.requirements import Requirement
    source, missing = case
    def url(origin):
        return f"https://{origin}.invalid/cardurlprobe-1.0.tar.gz"
    req = "cardurlprobe @ " + url(source)
    with TemporaryDirectory() as root:
        info = Path(root, "cardurlprobe-1.0.dist-info")
        info.mkdir()
        (info / "METADATA").write_text(
            "Metadata-Version: 2.1\nName: cardurlprobe\nVersion: 1.0\n\n")
        (info / "direct_url.json").write_text(json.dumps(
            {"url": url("original"), "archive_info": {}}))
        sys.path.insert(0, root)
        try:
            rows = [list(row) for row in build.check_dependency(req)]
        finally:
            sys.path.remove(root)
    return rows, ([[str(Requirement(req))]] if missing else [])
