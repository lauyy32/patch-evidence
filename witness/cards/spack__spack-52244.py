"""Issue 52244 calls for declarations of explicit and implicit group roots.
Exercise spack.schema.Validator on spack.schema.env.schema for both supported
group shapes, interpreting 'explicit' as a boolean. This covers declaration
acceptance only, not the downstream installation, GC or image contents.
"""
CASES = [(False, "specs"), (True, "specs"), (False, "matrix"), (True, "matrix"), (None, "specs")]


def probe(case):
    from spack.schema import Validator
    from spack.schema.env import schema

    explicit, form = case
    group = {"group": "compiler", form: ["gcc"] if form == "specs" else [["gcc"]]}
    if explicit is not None:
        group["explicit"] = explicit
    consumer = {"group": "apps", "needs": ["compiler"], "specs": ["zlib"]}
    manifest = {"spack": {"specs": [group, consumer]}}
    return Validator(schema).is_valid(manifest), True
