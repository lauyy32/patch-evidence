"""Issue requires one in-order emission per completed Qwen tool call.
Split the last delimiter across deltas (XML), or batch invalid JSON
and a valid successor after a previous emission (bracket). Follow
QwenToolParser's two formats and ignore generated IDs, never call tools."""
CASES = [("xml",), ("bracket",)]

def probe(case):
    import json
    from vllm_mlx.tool_parsers.qwen_tool_parser import QwenToolParser
    parser = QwenToolParser()
    def block(n):
        args = {"value": n}
        if case[0] == "xml":
            data = json.dumps({"name": "show", "arguments": args})
            return "<tool_call>" + data + "</tool_call>"
        return "[Calling tool: show(" + json.dumps(args) + ")]"
    second = block(2)
    if case[0] == "xml":
        chunks = [block(1), second[:-1], second[-1:]]
    else:
        chunks = [block(1), "[Calling tool: skip({bad})]" + second]
    previous, observed = "", []
    for text in chunks:
        event = parser.extract_tool_calls_streaming(previous, previous + text, text)
        previous += text
        for call in (event or {}).get("tool_calls") or []:
            fn = call["function"]
            args = fn["arguments"]
            if isinstance(args, str):
                args = json.loads(args)
            observed.append([call["index"], fn["name"], args])
    return observed, [[0, "show", {"value": 1}], [1, "show", {"value": 2}]]
