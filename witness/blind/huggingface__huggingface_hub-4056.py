"""Issue 4056 requires custom tqdm updates in non-TTY streams. Use the
original _get_progress_bar_context with several updates and a resumed bar,
then protect the default class's non-TTY suppression. No download."""
CASES = [(True, 4, [3, 2]), (False, 0, [1, 5])]

def probe(case):
    import io, logging, os
    from contextlib import redirect_stderr
    from unittest.mock import patch
    from tqdm.auto import tqdm
    from huggingface_hub.utils.tqdm import _get_progress_bar_context
    custom, initial, steps = case
    class Progress(tqdm):
        def __init__(self, *args, **kwargs):
            kwargs.pop("name", None)
            super().__init__(*args, **kwargs)
    with patch.dict(os.environ, {"TQDM_POSITION":"0"}), redirect_stderr(io.StringIO()):
        with _get_progress_bar_context(desc="sample", log_level=logging.WARNING,
                                       initial=initial, total=initial+sum(steps),
                                       tqdm_class=Progress if custom else None) as bar:
            seen, expected = [], []
            for step in steps:
                bar.update(step)
                seen.append(int(bar.n))
                initial += step if custom else 0
                expected.append(initial)
            return seen, expected
