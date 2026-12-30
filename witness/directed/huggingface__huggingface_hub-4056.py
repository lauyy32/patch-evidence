"""Issue 4056 asks for custom non-TTY progress even on a resumed download.
utils/tqdm.py forwards a group name to custom bars and reuses an existing
bar without closing it. Verify named updates and the borrowed-bar path offline.
"""
CASES = [(False, 3, "files.read"), (True, 0, "local")]

def probe(case):
    import io
    import logging
    from tqdm.auto import tqdm
    from huggingface_hub.utils.tqdm import _get_progress_bar_context
    borrow, start, name = case
    class Counter(tqdm):
        def __init__(self, *args, **kwargs):
            self.group = kwargs.pop("name", None)
            super().__init__(*args, file=io.StringIO(), **kwargs)
    existing = Counter(name=name, total=12, disable=False) if borrow else None
    try:
        with _get_progress_bar_context(desc="file", initial=start, total=12,
                name=name, log_level=logging.WARNING, tqdm_class=Counter,
                _tqdm_bar=existing) as bar:
            bar.update(2)
            bar.update(4)
            result = [bar.group, bar.n]
        if borrow:
            existing.update(1)
            result.append(existing.n)
        return result, [name, start+6] + ([7] if borrow else [])
    finally:
        if existing is not None:
            existing.close()
