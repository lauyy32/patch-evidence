"""canvasapi.util.obj_or_str must accept literal feature names and retain the
object branch used in Account.get_feature_flag, with a tuple of object types.
The regression case also covers a string that has an attribute of the given name."""
CASES = [
    ("literal", "name", "new_quizzes"),
    ("literal", "name", "012"),
    ("literal", "name", "FEATURE_X"),
    ("literal", "name", ""),
    ("literal", "title", "canvas"),
    ("object", "name", "new_quizzes"),
    ("object", "name", 15),
]
def probe(case):
    from canvasapi.util import obj_or_str
    kind, attr, value = case
    class Feature:
        pass
    obj = Feature()
    setattr(obj, attr, value)
    try:
        answer = obj_or_str(obj if kind == "object" else value, attr, (Feature,))
    except (AttributeError, TypeError):
        return ["rejected"], str(value)
    return [isinstance(answer, str), answer if isinstance(answer, str) else None], [True, str(value)]
