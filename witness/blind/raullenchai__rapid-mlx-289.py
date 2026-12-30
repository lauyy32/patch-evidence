"""The issue requires correct reassembly even when a delta completes
a partial channel marker. Vary where the same Gemma4ReasoningParser
stream is cut, checking both a split close and significant whitespace
before the close. Ignore outer wrapping whitespace only."""
CASES = [("<|channel>thought\nplan now<channel", "|><|channel>content\nAll", " done<channel|>"),
         ("<|channel>thought\nplan", " now<channel|><|channel>content\nAll", " done<channel|>")]

def probe(case):
    from vllm_mlx.reasoning.gemma4_parser import Gemma4ReasoningParser
    parser = Gemma4ReasoningParser()
    seen = reasoning = content = ""
    for text in case:
        message = parser.extract_reasoning_streaming(seen, seen + text, text)
        seen += text
        if message is not None:
            reasoning += message.reasoning or ""
            content += message.content or ""
    last = parser.finalize_streaming(seen)
    if last is not None:
        reasoning += last.reasoning or ""
        content += last.content or ""
    return [reasoning.strip(), content.strip()], ["plan now", "All done"]
