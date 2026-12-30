"""Issue 4087 and checks.has_only_additional_properties_in_non_body_parameters
exempt only extra keys. Keep a required query string missing or supplied
alongside an unknown key and a valid optional one. No other components vary.
"""
CASES = [({"q": "docs", "extra": "yes"}, True),
         ({"q": "docs", "page": "one", "extra": "yes"}, False)]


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

    query, expected = case
    where = ParameterLocation.QUERY
    phase = FuzzingPhaseData(description="Violates `additionalProperties` (False)",
                             parameter=None, parameter_location=where, location=None)
    method = "get"
    operation = {"parameters": [
        {"name": "page", "in": "query", "required": True, "schema": {"type": "string"}},
        {"name": "q", "in": "query", "schema": {"type": "string"}},
    ]}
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
        return True, expected
    return False, expected
