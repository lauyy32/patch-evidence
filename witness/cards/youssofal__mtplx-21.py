"""mtplx.server.openai._ToolAwareContentStreamTranslator is the issue's
explicit target. Stream a toy preamble plus complete markup, splitting the
marker over chunks. Compare normalized content and emitted function names.
No model, server, file access or tool execution."""
CASES = [("Checking.", 0, 1), ("Checking.", 4, 1), ("Next", 2, 2),
         ("Working", 1, 1), ("", 2, 1), ("No action.", 4, 0)]
def probe(case):
    from mtplx.server.openai import _ToolAwareContentStreamTranslator
    prefix, width, n = case
    tools = [{"type":"function","function":{"name":"echo","parameters":{"type":"object","properties":{"text":{"type":"string"}}}}}]
    target = _ToolAwareContentStreamTranslator(tools=tools, argument_chunk_chars=64)
    markup = "<tool_call>\n<function=echo>\n<parameter=text>\nhello\n</parameter>\n</function>\n</tool_call>"
    text = prefix + "\n\n" + "\n".join([markup]*n)
    out = []
    width = width or len(text)
    for i in range(0, len(text), width):
        out.extend(target.feed("content", text[i:i+width]))
    out.extend(target.finish())
    content = "".join(d.get("content") or "" for d in out).strip()
    names = [c["function"]["name"] for d in out for c in (d.get("tool_calls") or []) if c.get("function", {}).get("name")]
    return [content, names], [prefix, ["echo"]*n]
