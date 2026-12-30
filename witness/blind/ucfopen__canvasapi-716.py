"""Account.get_feature_flag calls util.obj_or_str(feature, 'name', (Feature,)).
A str subclass may carry a separate name, yet its feature key is the string
itself. For a real Feature, use its name even when __str__ has display text.
Exercise the helper alone without issuing a request.
"""
CASES = [
    ("string", "beta_ui"),
    ("object", "compact_grades"),
]

def probe(case):
    from canvasapi.feature import Feature
    from canvasapi.util import obj_or_str

    class FeatureKey(str):
        name = "metadata"

    mode, key = case
    if mode == "string":
        value = FeatureKey(key)
    else:
        value = Feature(None, {"name": key, "display_name": "Grades", "applies_to": "Course"})
    try:
        result = obj_or_str(value, "name", (Feature,))
    except (TypeError, AttributeError):
        return "rejected", key
    return result, key
