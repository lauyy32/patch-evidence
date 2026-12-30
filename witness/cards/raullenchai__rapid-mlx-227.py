"""Qwen3 migration. The issue specifies explicit tags, implicit opening and plain output in output_router.py.
Use a minimal tokenizer like tests/test_output_router.py. Only check full sequence routing, no model inference."""
CASES = [
    (("<think>", "A", "</think>", "B"), "A", "B"),
    (("A", "</think>", "B"), "A", "B"),
    (("A", "B"), "", "AB"),
    (("<think>", "B", "B", "</think>", "A", "B"), "BB", "AB"),
    (("A", "B", "</think>", "B", "A"), "AB", "BA"),
]

def probe(case):
    from vllm_mlx.output_router import OutputRouter
    tokens, left, right = case
    vocab = {"<think>": 151667, "</think>": 151668, "A": 32, "B": 33}
    words = {v: k for k, v in vocab.items()}
    class Tokenizer:
        def get_vocab(self):
            return vocab
        def decode(self, ids, **kwargs):
            return "".join(words[i] for i in ids)
    router = OutputRouter.from_tokenizer(Tokenizer())
    if router is None:
        return "unsupported", [left, right]
    out = router.feed_sequence([vocab[t] for t in tokens])
    return [out.get("reasoning") or "", out.get("content") or ""], [left, right]
