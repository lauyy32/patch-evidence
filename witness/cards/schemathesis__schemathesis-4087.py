"""Issue 4087 and test_checks.test_negative_data_rejection_on_additional_properties
permit a 200 when only undeclared query keys were added. Known params are
valid on the wire and no body, header or path is negated. No HTTP calls.
"""
CASES = [("", "false", "integer", "3"), ("x-schemathesis-unknown-property", "x", "boolean", "true"),
         ("unknown", "x", "integer", 5), ("", "false", "string", "abc"),
         ("extra", "true", "number", "1.2"), ("extra", "true", None, None)]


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

    extra, unknown, kind, value = case
    where = ParameterLocation.QUERY
    phase = FuzzingPhaseData(description="Violates `additionalProperties` (False)",
                             parameter=None, parameter_location=where, location=None)
    method = "get"
    operation = {"parameters": []}
    query = {extra: unknown}
    if kind:
        operation["parameters"].append({"name": "key", "in": "query", "schema": {"type": kind}})
        query["key"] = value
    payload = {"query": query}
    request = requests.Request("GET", "https://example.invalid/data", params=query)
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
