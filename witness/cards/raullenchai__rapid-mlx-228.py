"""DeepSeek R1 migration. Preserve implicit opening, explicit tags and plain text documented in reasoning/deepseek_r1_parser.py.
Use a minimal tokenizer like tests/test_output_router.py. Only check full sequence routing, no model inference."""
CASES = [
    (("A", "</think>", "B"), "A", "B"),
    (("<think>", "A", "</think>", "B"), "A", "B"),
    (("A", "B"), "", "AB"),
    (("<think>", "B", "B", "</think>", "A", "B"), "BB", "AB"),
    (("A", "B", "</think>", "B", "A"), "AB", "BA"),
]

def probe(case):
    from vllm_mlx.output_router import OutputRouter
    tokens, left, right = case
    vocab = {"<think>": 128798, "</think>": 128799, "A": 32, "B": 33}
    vocab.update({"<｜begin▁of▁sentence｜>": 0, "<｜end▁of▁sentence｜>": 1})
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
