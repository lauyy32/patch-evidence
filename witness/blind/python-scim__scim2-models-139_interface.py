"""SCIMValidator must enforce User.user_name (Required.true in
resources/user.py) for a creation dict yet let an existing instance
pass through, as specified by the issue's Annotated interface.
Compare identical incomplete data without inspecting error strings."""
CASES = [("mapping",), ("instance",)]

def probe(case):
    from typing import Annotated
    from pydantic import TypeAdapter, ValidationError
    from scim2_models import User, Context
    try:
        import scim2_models.annotated as markers
    except ModuleNotFoundError as error:
        if error.name != "scim2_models.annotated":
            raise
        return "absent", "SCIMValidator"
    if not hasattr(markers, "SCIMValidator"):
        return "absent", "SCIMValidator"
    validator = markers.SCIMValidator(Context.RESOURCE_CREATION_REQUEST)
    adapter = TypeAdapter(Annotated[User, validator])
    data = {"displayName": "Example", "id": "456"}
    if case[0] == "mapping":
        try:
            adapter.validate_python(data)
        except ValidationError:
            return "rejected", "rejected"
        return "accepted", "rejected"
    user = User.model_validate(data)
    try:
        result = adapter.validate_python(user)
    except ValidationError:
        return "rejected", "unchanged"
    return [result is user, result.id, result.display_name], [True, "456", "Example"]
