"""The specified Annotated markers must apply the SCIM context to dicts, preserve existing users and omit write-only data on response. Use the User schema in resources/user.py and the issue's exact marker interface."""
CASES = [
    ("validate", "RESOURCE_CREATION_REQUEST"),
    ("validate", "RESOURCE_REPLACEMENT_REQUEST"),
    ("instance", "RESOURCE_CREATION_REQUEST"),
    ("serialize", "RESOURCE_QUERY_RESPONSE"),
    ("serialize", "RESOURCE_CREATION_RESPONSE"),
]

def probe(case):
    import json
    from typing import Annotated
    from pydantic import TypeAdapter
    from scim2_models import User, Context
    try:
        import scim2_models.annotated as markers
    except ModuleNotFoundError as err:
        if err.name != "scim2_models.annotated":
            raise
        return "absent", "annotated"
    mode, name = case
    ctx = getattr(Context, name)
    payload = {"userName": "alice", "id": "123"}
    if mode == "serialize":
        if not hasattr(markers, "SCIMSerializer"):
            return "absent", "SCIMSerializer"
        user = User.model_validate(dict(payload, password="example"))
        adapter = TypeAdapter(Annotated[User, markers.SCIMSerializer(ctx)])
        obj = json.loads(adapter.dump_json(user))
        if isinstance(obj, str):
            obj = json.loads(obj)
        return [obj.get("id"), obj.get("userName", obj.get("user_name")), "password" in obj], ["123", "alice", False]
    if not hasattr(markers, "SCIMValidator"):
        return "absent", "SCIMValidator"
    adapter = TypeAdapter(Annotated[User, markers.SCIMValidator(ctx)])
    if mode == "instance":
        user = User.model_validate(payload)
        out = adapter.validate_python(user)
        return [out is user, out.id], [True, "123"]
    out = adapter.validate_python(payload)
    return [out.user_name, out.id], ["alice", None]
