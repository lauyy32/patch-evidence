"""Issue specifies stable contiguous indices and exactly-once completion in QwenToolParser. Stream one complete block per delta using the parser's two documented formats. No invocation of tools."""
CASES = [
    ("xml", ("first", "next")),
    ("bracket", ("first", "next")),
    ("xml", ("first", None, "next")),
    ("bracket", (None, "first", "next")),
    ("xml", ("first",)),
    ("bracket", ("first",)),
    ("xml", ("first", "first", "next")),
    ("bracket", ("first", None, "next")),
]

def probe(case):
    import json
    from vllm_mlx.tool_parsers.qwen_tool_parser import QwenToolParser
    style, names = case
    parser = QwenToolParser()
    prev, actual = "", []
    for name in names:
        if style == "xml":
            payload = json.dumps({"name": name, "arguments": {}}) if name else "{bad}"
            chunk = "<tool_call>" + payload + "</tool_call>"
        else:
            chunk = "[Calling tool: " + (name + "({})" if name else "bad({bad})") + "]"
        delta = parser.extract_tool_calls_streaming(prev, prev + chunk, chunk)
        prev += chunk
        for tc in (delta or {}).get("tool_calls", []) or []:
            actual.append([tc["index"], tc["function"]["name"]])
    return actual, [[i, name] for i, name in enumerate(n for n in names if n)]
