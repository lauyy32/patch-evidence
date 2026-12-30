"""QwenToolParser must emit each valid completed block exactly once.
Split the last XML closing tag across chunks. For bracket syntax, the
first valid block closes as the next opens, after a malformed block."""
CASES = [("xml",), ("bracket",)]

def probe(case):
    from vllm_mlx.tool_parsers.qwen_tool_parser import QwenToolParser
    parser = QwenToolParser()
    if case[0] == "xml":
        chunks = ['<tool_call>{"name":"first","arguments":{}}</tool_call>',
                  '<tool_call>{"name":"second","arguments":{}}</tool_', 'call>']
        expected = [[[0, "first"]], [], [[1, "second"]]]
    else:
        chunks = ["[Calling tool: discard({bad})]",
                  "[Calling tool: first({})][Calling tool: second(", "{})]"]
        expected = [[], [[0, "first"]], [[1, "second"]]]
    stream = ""
    observed = []
    for part in chunks:
        delta = parser.extract_tool_calls_streaming(stream, stream + part, part)
        stream += part
        calls = (delta or {}).get("tool_calls") or []
        observed.append([[call["index"], call["function"]["name"]] for call in calls])
    return observed, expected
