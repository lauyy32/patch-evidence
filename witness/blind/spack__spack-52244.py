"""Issue 52244 requires containerize to preserve group root flags.
Inspect the YAML emitted by container/writers.PathContext.manifest.
Check omitted-true defaults and independent flags across dependent groups,
without installing packages or running garbage collection.
"""
CASES = [(False, None), (True, False)]

def probe(case):
    from spack.container.writers import PathContext
    from spack.schema import Validator
    from spack.schema.env import schema
    import spack.util.spack_yaml as syaml
    tool, app = case
    groups = [{"group": "tools", "specs": ["gcc"], "explicit": tool},
              {"group": "apps", "needs": ["tools"], "specs": ["zlib"]}]
    if app is not None:
        groups[1]["explicit"] = app
    wanted = {"tools": tool, "apps": True if app is None else app}
    if not Validator(schema).is_valid({"spack": {"specs": groups}}):
        return "invalid manifest", wanted
    config = {"spack": {"specs": groups, "container": {
        "format": "docker", "images": {"os": "ubuntu:22.04", "spack": "develop"}}}}
    manifest = syaml.load(PathContext(config, None).manifest)
    specs = manifest["spack"]["specs"]
    return {g["group"]: g.get("explicit", True) for g in specs if isinstance(g, dict)}, wanted
