"""Issue 52244 lets a needed group stay explicit and an independent one be
implicit. Check env.schema and PathContext.manifest on those declarations,
including the omitted default. No build, installation or actual GC.
"""
CASES = [(True, False), (None, False)]


def probe(case):
    from spack.schema import Validator
    from spack.schema.env import schema
    from spack.container.writers import PathContext
    from spack.util import spack_yaml as syaml

    requested, standalone = case
    tool = {"group": "tool", "specs": ["gcc"]}
    if requested is not None:
        tool["explicit"] = requested
    groups = [tool, {"group": "app", "needs": ["tool"], "specs": ["zlib"]},
              {"group": "utils", "explicit": standalone, "matrix": [["cmake"]]}]
    config = {"spack": {"specs": groups}}
    expected = {"tool": True, "app": True, "utils": False}
    if not Validator(schema).is_valid(config):
        return "rejected declaration", expected
    config["spack"]["container"] = {"format": "docker", "images": {"build": "builder", "final": "runtime"}}
    manifest = syaml.load(PathContext(config, None).manifest)
    return {g["group"]: g.get("explicit", True) for g in manifest["spack"]["specs"]}, expected
