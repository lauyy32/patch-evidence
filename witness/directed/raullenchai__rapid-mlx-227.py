"""Qwen3 uses the two literal think tags. OutputRouter.feed suppresses
control tokens. Check that a declared end token stays out of the final
content, and ordinary words in an untagged answer pass through."""
CASES = [((151667, 33, 151668, 34, 151645), "detail", "answer"),
         ((35, 36), "", "thinking response")]

def probe(case):
    from vllm_mlx.output_router import OutputRouter
    ids, reasoning, content = case
    tokens = {151667: "<think>", 151668: "</think>", 151645: "<|im_end|>",
              33: "detail", 34: "answer", 35: " thinking", 36: " response"}

    class Tokenizer:
        eos_token_id = 151645
        eos_token = "<|im_end|>"
        def get_vocab(self):
            return {text: i for i, text in tokens.items()}
        def decode(self, ids, **kw):
            return "".join(tokens[i] for i in ids)

    router = OutputRouter.from_tokenizer(Tokenizer())
    if router is None:
        return "unsupported", [reasoning, content]
    out = router.feed_sequence(list(ids))
    return [out.get("reasoning") or "", out.get("content") or ""], [reasoning, content]
