"""DeepSeekR1ReasoningParser.extract_reasoning treats a closing tag
alone as an implicit opening and no tags as plain content. Include
the issue's Unicode sentence markers, suppressed by OutputRouter's
BOS/EOS rule. Check full output only, without streaming assumptions."""
CASES = [((0, 32, 33, 128799, 34, 1), "step one", "done"),
         ((0, 32, 33, 1), "", "step one")]

def probe(case):
    from vllm_mlx.output_router import OutputRouter
    ids, reasoning, content = case
    words = {0: "<｜begin▁of▁sentence｜>", 1: "<｜end▁of▁sentence｜>",
             128798: "<think>", 128799: "</think>",
             32: "step", 33: " one", 34: "done"}
    class Tokenizer:
        bos_token_id = 0
        eos_token_id = 1
        def get_vocab(self):
            return {text: i for i, text in words.items()}
        def decode(self, ids, **kwargs):
            return "".join(words[i] for i in ids)
    router = OutputRouter.from_tokenizer(Tokenizer())
    if router is None:
        return "unsupported", [reasoning, content]
    output = router.feed_sequence(list(ids))
    return [output["reasoning"] or "", output["content"] or ""], [reasoning, content]
