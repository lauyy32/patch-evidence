"""DeepSeekR1ReasoningParser treats ordinary words as content without tags.
A vocabulary can contain both unicode word pieces and literal think tags.
Only the latter delimit the implicit reasoning prefix in the second case."""
CASES = [((30, 31, 32), "", "thinking response text"),
         ((33, 128799, 31, 32), "analysis", "response text")]

def probe(case):
    from vllm_mlx.output_router import OutputRouter
    ids, reasoning, content = case
    vocab = {"<think>": 128798, "</think>": 128799,
             "<\uff5cbegin\u2581of\u2581sentence\uff5c>": 0,
             "<\uff5cend\u2581of\u2581sentence\uff5c>": 1,
             "\u2581thinking": 30, "\u2581response": 31, "\u2581text": 32, "analysis": 33}
    tokens = {i: text.replace("\u2581", " ") for text, i in vocab.items()}

    class Tokenizer:
        def get_vocab(self):
            return vocab
        def decode(self, ids, **kw):
            return "".join(tokens[i] for i in ids)

    router = OutputRouter.from_tokenizer(Tokenizer())
    if router is None:
        return "unsupported", [reasoning, content]
    out = router.feed_sequence(list(ids))
    return [out.get("reasoning") or "", out.get("content") or ""], [reasoning, content]
