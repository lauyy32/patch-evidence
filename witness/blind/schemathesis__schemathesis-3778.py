"""The issue accepts text serialized as a multipart binary field.
For specs.openapi.checks.negative_data_rejection contrast an integer
rendered as file text with an absent required file in the same schema.
Simulate HTTP 200 locally, without sending a request."""
CASES = [(True, False), (False, True)]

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
    present, report = case
    media = "multipart/form-data"
    fields = {"data": {"type": "string", "format": "binary"}, "label": {"type": "string"}}
    schema = {"type": "object", "required": ["data"], "properties": fields}
    post = {"requestBody": {"required": True, "content": {media: {"schema": schema}}},
            "responses": {"200": {"description": "OK"}, "400": {"description": "Bad Request"}}}
    spec = {"openapi": "3.1.0", "info": {"title": "Files", "version": "1"},
            "paths": {"/upload": {"post": post}}}
    op = schemathesis.openapi.from_dict(spec)["/upload"]["POST"]
    where, mode = ParameterLocation.BODY, GenerationMode.NEGATIVE
    description = ("Object with invalid 'data' value: Incorrect type" if present
                   else "Missing required property 'data'")
    phase = FuzzingPhaseData(description=description, parameter=None,
                             parameter_location=where, location=None)
    meta = CaseMetadata(generation=GenerationInfo(time=0.1, mode=mode),
                        components={where: ComponentInfo(mode=mode)},
                        phase=PhaseInfo(name=TestPhase.FUZZING, data=phase))
    body = {"label": "sample"}
    wire = '--part\r\nContent-Disposition: form-data; name="label"\r\n\r\nsample\r\n'
    if present:
        body["data"] = 17
        wire += '--part\r\nContent-Disposition: form-data; name="data"; filename="data"\r\n\r\n17\r\n'
    generated = op.Case(_meta=meta, media_type=media, body=body)
    request = requests.Request("POST", "https://example.invalid/upload",
                               data=(wire + "--part--\r\n").encode(),
                               headers={"Content-Type": media + "; boundary=part"})
    response = Response(200, {}, b"", request.prepare(), 0.1, True)
    ctx = CheckContext(override=None, auth=None, headers=None,
                       config=ChecksConfig(), transport_kwargs=None)
    try:
        negative_data_rejection(ctx, response, generated)
    except AcceptedNegativeData:
        return True, report
    return False, report
