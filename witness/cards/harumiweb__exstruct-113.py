"""Issue 113 targets lazy exports. Existing src/exstruct/__init__.py exposes process_excel via a wrapper, with an import-light public path. Only check that importing these symbols does not pull in specified heavyweight dependencies. Do not judge elapsed time or require a particular lazy mechanism."""
CASES = [("process_excel",), ("extract",), ("export",)]

def probe(case):
    import sys
    names = ("numpy", "pandas", "xlwings")
    before = {key for key in names if key in sys.modules}
    import exstruct
    method = getattr(exstruct, case[0])
    added = sorted({key for key in names if key in sys.modules}-before)
    return [callable(method), added], [True, []]
