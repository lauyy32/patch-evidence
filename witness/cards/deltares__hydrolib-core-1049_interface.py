"""Issue 1049 specifies distinct default, assignment and constructor behavior for FMModel.output.outputdir. hydrolib/core/dflowfm/mdu/models.py defines Output and its neighboring waqoutputdir as optional paths. Preserve the latter's ordinary empty-path conversion."""
CASES = [("assign","outputdir","", "string",""), ("default","outputdir","", "string",""),
         ("init","outputdir","", "string",""), ("init","outputdir",None,"string",""),
         ("assign","outputdir",None,"none",None), ("init","outputdir","some/path","path","some/path"),
         ("assign","outputdir","dir","path","dir"), ("assign","waqoutputdir","","path",".")]

def probe(case):
    from pathlib import Path
    from hydrolib.core.dflowfm.mdu.models import FMModel
    mode, field, value, kind, want = case
    obj = FMModel(output={field:value}) if mode == "init" else FMModel()
    if mode == "assign":
        setattr(obj.output, field, value)
    actual = getattr(obj.output, field)
    tag = "none" if actual is None else "path" if isinstance(actual, Path) else "string" if isinstance(actual, str) else "other"
    return [tag, None if actual is None else str(actual)], [kind, want]
