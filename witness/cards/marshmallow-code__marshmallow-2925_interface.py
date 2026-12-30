"""The issue requires immediate rejection of bases missing their type hook.
src/marshmallow/fields.py declares num_type and mapping_type. Check both
families plus complete user subclasses without testing exception wording."""
CASES=[("Number","abstract"),("Mapping","abstract"),("Number","incomplete"),
       ("Mapping","incomplete"),("Number","custom"),("Mapping","custom"),
       ("Integer","builtin"),("Dict","builtin")]
def probe(case):
    from marshmallow import fields
    name,mode=case
    cls=getattr(fields,name)
    mapping=name in ("Mapping","Dict")
    if mode=="incomplete":
        cls=type("Incomplete",(cls,),{})
    if mode in ("abstract","incomplete"):
        try:
            cls()
        except TypeError:
            return "TypeError","TypeError"
        return "constructed","TypeError"
    if mode=="custom":
        cls=type("Custom",(cls,),{"mapping_type":dict} if mapping else {"num_type":int})
    arg={"x":5} if mapping else "17"
    return cls().deserialize(arg),({"x":5} if mapping else 17)
