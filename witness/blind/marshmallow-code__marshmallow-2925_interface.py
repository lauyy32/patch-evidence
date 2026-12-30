"""Issue 2925 requires immediate rejection for missing hooks and usable
concrete descendants. Check inherited num_type and mapping_type from
marshmallow.fields with real conversions, including an abstract middle class."""
CASES = [("Number", "num_type", "3.25", 3.25),
         ("Mapping", "mapping_type", {"a":"12"}, {"a":12})]

def probe(case):
    from marshmallow import fields
    name, hook, raw, expected = case
    base = getattr(fields, name)
    class Intermediate(base):
        pass
    class Unfinished(Intermediate):
        pass
    status = []
    for field in (base, Unfinished):
        try:
            field()
        except TypeError:
            status.append("rejected")
        else:
            status.append("constructed")
    concrete = type("Concrete", (Intermediate,), {hook: float if name == "Number" else dict})
    class Child(concrete):
        pass
    kwargs = {"values": fields.Integer()} if name == "Mapping" else {}
    instance = Child(**kwargs)
    return [status, instance.deserialize(raw)], [["rejected", "rejected"], expected]
