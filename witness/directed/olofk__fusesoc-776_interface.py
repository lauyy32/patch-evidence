"""Fusesoc.parse_errors must expose all core parse failures during a scan.
utils.yaml_read can fail while constructing a YAML date, before schema
validation. Also check a schema error and a valid sibling in the same scan."""
CASES = [("description: 2023-02-29\n",), ("filesets: wrong_type\n",)]

def probe(case):
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from fusesoc.config import Config
    from fusesoc.fusesoc import Fusesoc
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        lib = root / "cores"
        lib.mkdir()
        conf = root / "fusesoc.conf"
        conf.write_text(f"[main]\ncache_root = {tmp}/cache\nlibrary_root = {tmp}/lib\ncores_root = {lib}\n")
        (lib / "valid.core").write_text("CAPI=2:\nname: acme:logic:valid:1.0\n")
        (lib / "broken.core").write_text("CAPI=2:\nname: acme:logic:broken:1.0\n" + case[0])
        rows = getattr(Fusesoc(Config(str(conf))), "parse_errors", None)
        if not isinstance(rows, list) or not all(
            isinstance(row, tuple) and len(row) == 2 and
            all(isinstance(s, str) and s.strip() for s in row) for row in rows
        ):
            return "bad schema", "list of pairs"
        return [Path(path).name for path, message in rows], ["broken.core"]
