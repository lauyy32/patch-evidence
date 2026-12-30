"""Issue 2925 requires immediate rejection until a concrete hook exists.
src/marshmallow/fields.py declares mapping_type independently of key/value
fields. Exercise a typed but incomplete Mapping, then a user Number inside a concrete Mapping.
"""
CASES = [("incomplete",), ("complete",)]

def probe(case):
    from marshmallow import fields
    class Container(fields.Mapping):
        mapping_type: type[dict]
    if case[0] == "incomplete":
        try:
            Container(keys=fields.String(), values=fields.Integer())
        except TypeError:
            return "TypeError", "TypeError"
        return "constructed", "TypeError"
    class Concrete(Container):
        mapping_type = dict
    class Value(fields.Number):
        num_type = int
    try:
        field = Concrete(values=Value(as_string=True))
    except TypeError:
        return "TypeError", "constructed"
    loaded = field.deserialize({"a": "19"})
    dumped = field.serialize("data", {"data": loaded})
    return [loaded, dumped], [{"a": 19}, {"a": "19"}]
