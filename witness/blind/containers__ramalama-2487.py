"""Issue 2487 requires load_cdi_config to merge all devices and retain
the first entry on a name collision. Reverse directory priority for JSON and
YAML, distinguishing equal names by their CDI container edits."""
CASES = [(False, "first"), (True, "second")]

def probe(case):
    import json
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from ramalama.common import load_cdi_config
    reverse, kept = case
    with TemporaryDirectory() as tmp:
        roots = []
        for tag, file, kind, extra in [
            ("first", "plugin.json", "k8s.device-plugin.nvidia.com/gpu", "GPU-abc"),
            ("second", "card.yaml", "nvidia.com/gpu", "all"),
        ]:
            root = Path(tmp, tag)
            root.mkdir()
            roots.append(str(root))
            devices = [{"name": n, "containerEdits": {"env": ["SOURCE=" + tag]}}
                       for n in ["GPU-123", extra]]
            (root / file).write_text(json.dumps({"cdiVersion": "0.5.0", "kind": kind, "devices": devices}))
        config = load_cdi_config(roots[::-1] if reverse else roots)
        devices = (config or {}).get("devices", [])
        tags = [d.get("containerEdits", {}).get("env") for d in devices if d["name"] == "GPU-123"]
        return [sorted(d["name"] for d in devices), tags], [["GPU-123", "GPU-abc", "all"], [["SOURCE=" + kept]]]
