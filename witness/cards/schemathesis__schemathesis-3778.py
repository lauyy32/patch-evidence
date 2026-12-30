"""Issue 3778 treats text in a required multipart binary field as valid data.
Use the isolated check in specs/openapi/checks.py, with metadata as in test_checks.py.
Only data is mutated, with no other violations or constraints on the content.
"""
CASES = [({},), (None,), ("{}",), ("None",), ("text",), ({"a": 2},)]


def probe(case):
    import requests
    import schemathesis
    from schemathesis.checks import CheckContext
    from schemathesis.config._checks import ChecksConfig
    from schemathesis.core.failures import AcceptedNegativeData
    from schemathesis.core.parameters import ParameterLocation
    from schemathesis.core.transport import Response
    from schemathesis.generation import GenerationMode
    from schemathesis.generation.meta import (
        CaseMetadata, ComponentInfo, FuzzingPhaseData, GenerationInfo, PhaseInfo, TestPhase,
    )
    from schemathesis.specs.openapi.checks import negative_data_rejection

    value, = case
    where = ParameterLocation.BODY
    phase = FuzzingPhaseData(description="Object with invalid 'data' value: Incorrect type",
                             parameter=None, parameter_location=where, location=None)
    schema = {"type": "object", "required": ["data"], "properties": {
        "data": {"type": "string", "format": "binary", "nullable": True}}}
    method = "post"
    media = "multipart/form-data"
    operation = {"requestBody": {"required": True, "content": {media: {"schema": schema}}}}
    payload = {"media_type": media, "body": {"data": value}}
    request = requests.Request("POST", "https://example.invalid/data", files={"data": str(value)})
    neg = GenerationMode.NEGATIVE
    meta = CaseMetadata(
        generation=GenerationInfo(time=0.1, mode=neg),
        components={where: ComponentInfo(mode=neg)},
        phase=PhaseInfo(name=TestPhase.FUZZING, data=phase),
    )
    operation["responses"] = {"200": {"description": "OK"}, "400": {"description": "Bad Request"}}
    spec = {"openapi": "3.1.0", "info": {"title": "Sample", "version": "1.0"},
            "paths": {"/data": {method: operation}}}
    op = schemathesis.openapi.from_dict(spec)["/data"][method.upper()]
    generated = op.Case(_meta=meta, **payload)
    response = Response(200, {}, b"", request.prepare(), 0.1, True)
    ctx = CheckContext(override=None, auth=None, headers=None, config=ChecksConfig(), transport_kwargs=None)
    try:
        negative_data_rejection(ctx, response, generated)
    except AcceptedNegativeData:
        return "reported schema violation", "no violation"
    return "no violation", "no violation"
