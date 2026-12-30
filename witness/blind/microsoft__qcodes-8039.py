"""The issue requires the failing getter and missing name in the visible
Instrument traceback. Exercise inherited and nested getters through
DelegateAttributes.__getattr__, allowing explicit exception chaining."""
CASES = [("reading", "unconfigured_source"), ("summary", "absent_sensor")]


def probe(case):
    import traceback
    from qcodes import Instrument

    attr, missing = case

    class BaseMeter(Instrument):
        @property
        def reading(self):
            return getattr(self, missing)

    class Meter(BaseMeter):
        @property
        def summary(self):
            return self.reading

    obj = Meter("contract_meter")
    try:
        getattr(obj, attr)
    except AttributeError as error:
        trace = traceback.TracebackException.from_exception(error)
        shown = "".join(trace.format(chain=True))
        return [missing in shown, "in reading" in shown, "in " + attr in shown], [True] * 3
    finally:
        obj.close()
    return "returned", "AttributeError"
