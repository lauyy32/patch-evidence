"""Issue example requires the missing attribute and getter traceback to remain visible when an Instrument property fails. Check only this AttributeError path through DelegateAttributes."""
CASES = [("bar",), ("missing_setting",), ("lost_channel",), ("unknown_voltage",)]

def probe(case):
    import traceback
    from qcodes import Instrument
    name, = case
    class Foo(Instrument):
        @property
        def foo(self):
            return getattr(self, name)

    obj = Foo("foo")
    try:
        obj.foo
    except AttributeError as error:
        visible = traceback.TracebackException.from_exception(error)
        trace = "".join(visible.format(chain=True))
        return [name in trace, "in foo" in trace], [True, True]
    finally:
        obj.close()
    return "returned", "AttributeError"
