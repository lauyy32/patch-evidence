"""Issue 4056 expects a custom tqdm instance to count updates even with non-TTY output and a WARNING log level. Test huggingface_hub.utils.tqdm._get_progress_bar_context directly, without downloading files. No global disable policy changes."""
CASES = [(0,3,12), (2,5,20), (0,1,None), (5,5,10)]

def probe(case):
    import io, logging
    from tqdm.auto import tqdm
    from huggingface_hub.utils.tqdm import _get_progress_bar_context
    class Progress(tqdm):
        def __init__(self, *args, **kwargs):
            kwargs.pop("name",None)
            kwargs["file"] = io.StringIO()
            super().__init__(*args,**kwargs)
    initial, step, total = case
    with _get_progress_bar_context(desc="test",log_level=logging.WARNING,initial=initial,
                                   total=total,tqdm_class=Progress) as bar:
        bar.update(step)
        return bar.n, initial + step
