"""Issue 2487 specifies first-by-name deduplication in traversal order.
Exercise ramalama.common.load_cdi_config with a controlled directory listing
and real temporary files. Reverse lexical order in one case and span dirs in the other.
"""
CASES = [(False, "all", "0"), (True, "0", "all")]

def probe(case):
    import json
    import os
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from unittest.mock import patch
    from ramalama.common import load_cdi_config
    separate, dup, extra = case
    with TemporaryDirectory() as root:
        one, two = Path(root, "first"), Path(root, "second")
        one.mkdir()
        two.mkdir()
        dirs = [str(one), str(two)] if separate else [str(one)]
        listing = {d: [] for d in dirs}
        for folder, file, names, tag in [(dirs[0], "z.json", [dup], "first"),
                                         (dirs[-1], "a.yaml", [dup, extra], "last")]:
            listing[folder].append(file)
            devices = [{"name": n, "containerEdits": {"env": ["SOURCE=" + tag]}}
                       for n in names]
            Path(folder, file).write_text(json.dumps(dict(cdiVersion="0.5.0",
                kind="nvidia.com/gpu", devices=devices)))
        def walk(d):
            yield d, [], listing[d]
        with patch.object(os, "walk", walk):
            merged = load_cdi_config(dirs)
        rows = [] if merged is None else merged["devices"]
        actual = sorted([[d["name"], d["containerEdits"]["env"]] for d in rows])
        return actual, sorted([[dup, ["SOURCE=first"]], [extra, ["SOURCE=last"]]])
