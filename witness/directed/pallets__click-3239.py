"""Click Option distinguishes boolean flags from other typed flags.
The issue's omitted negative switch keeps True even for an explicit bool
type. The documented default=True activation still applies to integer zero."""
CASES = [("int", 0, 0), ("bool", "false", True)]

def probe(case):
    import click
    kind, value, expected = case

    @click.command()
    @click.option("--without-cache", "enabled", type=bool if kind == "bool" else int,
                  flag_value=value, default=True)
    def command(enabled):
        return enabled

    result = command.main(args=[], standalone_mode=False)
    return [type(result).__name__, result], [type(expected).__name__, expected]
