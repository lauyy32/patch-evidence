"""Fusesoc.parse_errors must expose a tuple for each failed core scan. Use unambiguously invalid CAPI2 types and a clean library, avoiding the debated empty-array case and message wording."""
CASES = [(1, False), (2, False), (1, True), (0, True)]

def probe(case):
    from fusesoc.config import Config
    from fusesoc.fusesoc import Fusesoc
    from pathlib import Path
    from tempfile import TemporaryDirectory
    count, with_good = case
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        cores = root / "cores"
        cores.mkdir()
        conf = root / "fusesoc.conf"
        conf.write_text(f"[main]\ncache_root = {tmp}/cache\nlibrary_root = {tmp}/lib\ncores_root = {cores}\n")
        names = [f"bad{i}.core" for i in range(count)]
        for i, name in enumerate(names):
            (cores / name).write_text(f"CAPI=2:\nname: test:vendor:b{i}:1.0\nfilesets:\n  rtl:\n    files: not_an_array\n")
        if with_good:
            (cores / "good.core").write_text("CAPI=2:\nname: test:vendor:foo:1.0\n")
        fs = Fusesoc(Config(str(conf)))
        rows = getattr(fs, "parse_errors", None)
        if not isinstance(rows, list):
            return "no list", "list"
        if not all(isinstance(r, tuple) and len(r) == 2 and all(isinstance(s, str) and s.strip() for s in r) for r in rows):
            return "bad schema", "path and error tuples"
        return sorted(Path(p).name for p, msg in rows), names
