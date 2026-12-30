"""The SCIMValidator contract applies creation rules to incoming dicts
and passes through constructed users. Test both at an Optional[User]
boundary, where a non-null dict still describes a User."""
CASES = [("dict",), ("instance",)]

def probe(case):
    from typing import Annotated, Optional
    from pydantic import TypeAdapter
    from scim2_models import Context, User
    try:
        import scim2_models.annotated as markers
    except ModuleNotFoundError as exc:
        if exc.name != "scim2_models.annotated":
            raise
        return "missing", "SCIMValidator"
    if not hasattr(markers, "SCIMValidator"):
        return "missing", "SCIMValidator"
    marker = markers.SCIMValidator(Context.RESOURCE_CREATION_REQUEST)
    adapter = TypeAdapter(Annotated[Optional[User], marker])
    payload = {"userName": "sample", "id": "existing-id"}
    if case[0] == "instance":
        user = User.model_validate(payload)
        result = adapter.validate_python(user)
        return [result is user, result.id], [True, "existing-id"]
    result = adapter.validate_python(payload)
    return [result.user_name, result.id], ["sample", None]
