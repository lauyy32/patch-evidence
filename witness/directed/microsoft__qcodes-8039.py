"""DelegateAttributes documents real attributes ahead of delegate dictionaries.
A faulty inherited Instrument property must show the missing lookup and getter
even when its name is delegated. A plain delegated key still resolves."""
CASES = [("reading",), ("units_label",)]

def probe(case):
    import traceback
    from qcodes import Instrument

    class Meter(Instrument):
        delegate_attr_dicts = [*Instrument.delegate_attr_dicts, "labels"]
        labels = {"reading": 12, "units_label": "mV"}

        @property
        def reading(self):
            return self.missing_probe_channel

    class BenchMeter(Meter):
        pass

    device = BenchMeter("bench_meter")
    try:
        if case[0] == "units_label":
            return device.units_label, "mV"
        try:
            value = device.reading
        except AttributeError as exc:
            trace = "".join(traceback.format_exception(exc))
            return ["missing_probe_channel" in trace, "in reading" in trace], [True, True]
        return value, "AttributeError"
    finally:
        device.close()
