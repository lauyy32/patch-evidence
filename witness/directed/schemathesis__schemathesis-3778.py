"""OpenAPI negative_schema uses get_validator to exclude valid values.
The issue permits JSON-looking text in a binary upload. Check this
under a nullable union and preserve the independent required-field rule."""
CASES = [({"data": "{}"}, True), ({}, False)]

def probe(case):
    import jsonschema_rs
    from schemathesis.core.parameters import ParameterLocation
    from schemathesis.specs.openapi.negative import CacheKey, get_validator
    body, expected = case
    binary = {"type": "string", "format": "binary"}
    schema = {"type": "object", "required": ["data"],
              "properties": {"data": {"anyOf": [binary, {"type": "null"}]}}}
    key = CacheKey("POST /upload", ParameterLocation.BODY, schema,
                   jsonschema_rs.Draft202012Validator, frozenset())
    return get_validator(key).is_valid(body), expected
