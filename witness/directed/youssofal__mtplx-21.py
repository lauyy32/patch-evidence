"""Issue 21 specifies content plus tool_calls from the stream translator.
Recover arguments by call index for two calls following a split marker,
then ensure an ordinary partial marker is flushed as text at end of input.
No tool invocation, client or model.
"""
CASES = [(["Check ", "two.\n<tool_", "ca", "ll>"], ["blue", "lime"], "Check two."),
         (["Keep ", "this <to", "ol_"], [], "Keep this <tool_")]


def probe(case):
    import json
    from mtplx.server.openai import _ToolAwareContentStreamTranslator

    pieces, words, expected_text = case
    schema = {"type": "object", "properties": {"text": {"type": "string"}}}
    tools = [{"type": "function", "function": {"name": "echo", "parameters": schema}}]
    stream = _ToolAwareContentStreamTranslator(tools=tools, argument_chunk_chars=3)
    chunks = list(pieces)
    for i, text in enumerate(words):
        if i:
            chunks.append("\n<tool_call>")
        chunks.append(f"\n<function=echo>\n<parameter=text>\n{text}\n</parameter>\n</function>\n</tool_call>")
    out = [d for chunk in chunks for d in stream.feed("content", chunk)]
    out.extend(stream.finish())
    content = "".join(d.get("content") or "" for d in out).strip()
    calls = {}
    for delta in out:
        for part in delta.get("tool_calls") or []:
            record = calls.setdefault(part["index"], ["", ""])
            fn = part.get("function") or {}
            record[0] += fn.get("name") or ""
            record[1] += fn.get("arguments") or ""
    actual = [[i, name, json.loads(args) if args else None] for i, (name, args) in sorted(calls.items())]
    expected = [[i, "echo", {"text": text}] for i, text in enumerate(words)]
    return [content, actual], [expected_text, expected]
