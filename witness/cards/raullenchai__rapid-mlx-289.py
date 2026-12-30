"""Gemma4 channel markers may fall inside a delta. The old gemma4_parser.py non-streaming format and issue require exact separation. Test complete markers only."""
CASES = [
    ("<|channel>thought\na", "b<channel|><|channel>content\nc", "d<channel|>"),
    ("<|channel>thought\nab<channel|><|channel>content\ncd<channel|>",),
    ("<|channel>thought\na", "b<channel|>c", "d"),
    ("<|channel>thought\na", "b<channel|><|channel>final\ncd<channel|>"),
    ("<|channel>thought\n", "ab", "<channel|>", "<|channel>content\n", "cd", "<channel|>"),
]

def probe(case):
    from vllm_mlx.reasoning.gemma4_parser import Gemma4ReasoningParser
    parser = Gemma4ReasoningParser()
    prev = left = right = ""
    for chunk in case:
        delta = parser.extract_reasoning_streaming(prev, prev + chunk, chunk)
        prev += chunk
        if delta is not None:
            left += delta.reasoning or ""
            right += delta.content or ""
    return [left.strip(), right.strip()], ["ab", "cd"]
