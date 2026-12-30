"""Gemma4ReasoningParser must suppress a close marker completed across
two deltas. Also preserve the exact leading space in a thought suffix
before an explicit content marker, as in the issue's streaming test."""
CASES = [(" tail<channel", "|>answer"), (" tail<channel|><|channel>contentanswer",)]

def probe(case):
    from vllm_mlx.reasoning.gemma4_parser import Gemma4ReasoningParser
    parser = Gemma4ReasoningParser()
    prev = ""
    left = right = ""
    for chunk in ("<|channel>thought\nstart", *case):
        out = parser.extract_reasoning_streaming(prev, prev + chunk, chunk)
        prev += chunk
        if out is not None:
            left += out.reasoning or ""
            right += out.content or ""
    return [left, right], ["start tail", "answer"]
