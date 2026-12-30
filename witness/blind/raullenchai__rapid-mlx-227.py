"""The issue requires OutputRouter.feed to switch on Qwen vocabulary
IDs. Stream an explicit block with a literal split closing tag inside it,
then check pure content spelling a tag with ordinary tokens. Use the
FakeTokenizer pattern from tests/test_output_router.py, no model."""
CASES = [((71, 5, 10, 6, 7, 72, 8), "x</think>y", "z"),
         ((9, 6, 5), "", "<think>x")]

def probe(case):
    from vllm_mlx.output_router import Channel, OutputRouter
    ids, reasoning, content = case
    words = {71: "<think>", 72: "</think>", 5: "x", 6: "ink>",
             7: "y", 8: "z", 9: "<th", 10: "</th"}
    class Tokenizer:
        def get_vocab(self):
            return {s: i for i, s in words.items()}
        def decode(self, ids, **kwargs):
            return "".join(words[i] for i in ids)
    router = OutputRouter.from_tokenizer(Tokenizer())
    expected = [reasoning, content]
    if router is None:
        return "unsupported", expected
    parts = {Channel.REASONING: "", Channel.CONTENT: ""}
    for token in ids:
        event = router.feed(token)
        if event is not None and event.channel in parts:
            parts[event.channel] += event.text
    return [parts[Channel.REASONING], parts[Channel.CONTENT]], expected
