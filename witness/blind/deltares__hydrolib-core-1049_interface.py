"""Issue 1049 distinguishes an empty output directory from the real path
'.'. Exercise FMModel.Output path coercion during construction and repeated
assignment, retaining the neighboring waqoutputdir conversion."""
CASES = [(".", "", None, [["path","."], ["str",""], ["none",None]]),
         (None, "runs/day", ".", [["str",""], ["path","runs/day"], ["path","."]])]

def probe(case):
    from pathlib import Path
    from hydrolib.core.dflowfm.mdu.models import FMModel
    initial, second, third, expected = case
    out = FMModel(output={"outputdir": initial, "waqoutputdir": ""}).output
    def describe(value):
        if value is None:
            return ["none", None]
        return ["path" if isinstance(value, Path) else type(value).__name__, str(value)]
    observed = [describe(out.outputdir)]
    for value in (second, third):
        out.outputdir = value
        observed.append(describe(out.outputdir))
    return [observed, describe(out.waqoutputdir)], [expected, ["path", "."]]
