"""Issue 1049 distinguishes construction from assignment of None. The Output
model in dflowfm/mdu/models.py accepts outputDir and waqOutputDir aliases.
Check repeated assignment after null and dot values, with the sibling unchanged.
"""
CASES = [("outputdir", None, [None, ""]), ("outputDir", "", [".", ""])]

def probe(case):
    from pathlib import Path
    from hydrolib.core.dflowfm.mdu.models import FMModel
    key, initial, steps = case
    output = FMModel(output={key: initial, "waqOutputDir": ""}).output
    def snapshot():
        value = output.outputdir
        own = ("path" if isinstance(value, Path) else
               "empty" if isinstance(value, str) and value == "" else
               "none" if value is None else "other")
        return [own, output.waqoutputdir == Path(".")]
    actual = [snapshot()]
    want = [["empty", True]]
    for value in steps:
        output.outputdir = value
        actual.append(snapshot())
        want.append(["none" if value is None else "empty" if value == "" else "path", True])
    return actual, want
