"""Click's negative boolean example requires True when omitted. Preserve
Option.get_default's documented flag_value special case for string flags.
An explicit bool type and short alias exercise ordinary command parsing."""
CASES = [((), True), (("-q",), False)]


def probe(case):
    import click

    args, enabled = case

    @click.command()
    @click.option("-q", "--no-audio", "audio", type=bool, is_flag=True, flag_value=False, default=True)
    @click.option("--compact", "style", flag_value="compact", default=True)
    def render(audio, style):
        return [type(audio).__name__, audio, style]

    return render.main(args=list(args), standalone_mode=False), ["bool", enabled, "compact"]
