"""The issue targets _ToolAwareContentStreamTranslator with text and several
calls. Reassemble arguments by _stream_tool_call_deltas index across a split
marker, and retain ordinary text ending in a possible marker prefix at finish.
Synthetic strings only, without dispatch.
"""
CASES = [
    ("Let me check.", ["north", "south"]),
    ("The current prefix is <too", []),
]

def probe(case):
    import json
    from mtplx.server.openai import _ToolAwareContentStreamTranslator

    prefix, labels = case
    schema = {"type": "object", "properties": {"label": {"type": "string"}}}
    tools = [{"type": "function", "function": {"name": "tag", "parameters": schema}}]
    stream = _ToolAwareContentStreamTranslator(tools=tools, argument_chunk_chars=3)
    chunks = [prefix[:-4], prefix[-4:]]
    for label in labels:
        chunks.extend(["\n<tool_ca", "ll>\n<function=tag>\n<parameter=label>\n",
                       label, "\n</parameter>\n</function>\n</tool_call>"])
    deltas = [d for chunk in chunks for d in stream.feed("content", chunk)]
    deltas.extend(stream.finish())
    text = "".join(d.get("content") or "" for d in deltas).strip()
    parts = {}
    for delta in deltas:
        for call in delta.get("tool_calls") or []:
            fn = call["function"]
            entry = parts.setdefault(call["index"], ["", ""])
            entry[0] += fn.get("name") or ""
            entry[1] += fn.get("arguments") or ""
    calls = [[i, name, json.loads(args)] for i, (name, args) in sorted(parts.items())]
    expected = [[i, "tag", {"label": s}] for i, s in enumerate(labels)]
    return [text, calls], [prefix, expected]
