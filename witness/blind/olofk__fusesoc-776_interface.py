"""Fusesoc.parse_errors must distinguish failures with the same basename.
CoreManager.find_cores skips FUSESOC_IGNORE subtrees. Check only the
reported paths and nonempty error strings for invalid CAPI2 field types."""
CASES = [(False, ["left", "right"]), (True, ["left"])]


def probe(case):
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from fusesoc.config import Config
    from fusesoc.fusesoc import Fusesoc

    ignore_right, want = case
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        cores = root / "cores"
        for side in ("left", "right"):
            folder = cores / side
            folder.mkdir(parents=True)
            (folder / "unit.core").write_text(
                f"CAPI=2:\nname: sample:lib:{side}:1.0\nfilesets:\n  rtl:\n    files: 42\n"
            )
        if ignore_right:
            (cores / "right" / "FUSESOC_IGNORE").touch()
        conf = root / "fusesoc.conf"
        conf.write_text(f"[main]\ncache_root = {tmp}/cache\nlibrary_root = {tmp}/lib\ncores_root = {cores}\n")
        rows = getattr(Fusesoc(Config(str(conf))), "parse_errors", None)
        if not isinstance(rows, list):
            return "absent", "list"
        paths = []
        for row in rows:
            if not isinstance(row, tuple) or len(row) != 2 or not all(isinstance(x, str) and x.strip() for x in row):
                return "bad entry", "path and message"
            paths.append(list(Path(row[0]).parts[-2:]))
        return sorted(paths), [[side, "unit.core"] for side in want]
