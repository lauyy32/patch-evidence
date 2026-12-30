"""Issue 3933 describes parsers taking first or last repeated page_size.
Exercise specs/openapi/checks.negative_data_rejection with one valid endpoint
of the repeated parameter and a 200. No inference about middle-only values.
"""
CASES = [(["0.52", "[]", "44"],), (["44", "[]"],), (["x", 1],),
         ([2, "bad"],), (["1", "1"],), (["bad", "{}", "2"],)]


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
    where = ParameterLocation.QUERY
    phase = FuzzingPhaseData(description="Invalid type array (expected integer)",
                             parameter="page_size", parameter_location=where, location=None)
    method = "get"
    operation = {"parameters": [{"name": "page_size", "in": "query", "schema": {"type": "integer"}}]}
    payload = {"query": {"page_size": value}}
    request = requests.Request("GET", "https://example.invalid/data", params=payload["query"])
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
