"""Issue 2487 requires NVidia CDI device discovery even behind a second vendor configuration. Use ramalama.common.find_in_cdi and its existing test_common.py external filesystem seam. No real devices or host configuration are read."""
CASES = [("yaml","all",False), ("json","0",False), ("yml","GPU-123",False), ("yaml","0",True)]

def probe(case):
    import json, os, tempfile
    from pathlib import Path
    from unittest.mock import patch
    from ramalama.common import find_in_cdi
    ext, device, reverse = case
    with tempfile.TemporaryDirectory() as root:
        first, second = "a-other.json", "nvidia."+ext
        for name, kind, devices in [(first,"other.com/dev",["abc"]), (second,"nvidia.com/gpu",["0","all","GPU-123456"])]:
            config = {"cdiVersion":"0.5.0","kind":kind,"devices":[{"name":n,"containerEdits":{}} for n in devices]}
            Path(root,name).write_text(json.dumps(config))
        def directories(path, *args, **kwargs):
            names = [second, first] if reverse else [first,second]
            return iter([(root, [], names)]) if str(path).rstrip("/") == "/etc/cdi" else iter([])
        with patch.object(os, "walk", directories):
            configured, missing = find_in_cdi([device])
        return [configured, missing], [[device], []]
