"""Issue 716 asks obj_or_str to accept strings while retaining object
lookup. Use its documented obj and attr keyword parameters for both
branches, including a str subclass whose attribute conflicts with its value.
"""
CASES = [("literal", "flag_alpha"), ("object", "flag_beta")]


def probe(case):
    from canvasapi.util import obj_or_str

    kind, name = case

    class Name(str):
        name = "other"

    class Feature:
        pass

    feature = Feature()
    feature.name = name
    value = Name(name) if kind == "literal" else feature
    try:
        result = obj_or_str(obj=value, attr="name", object_types=(Feature,))
    except (TypeError, AttributeError):
        return "rejected", name
    return result, name
