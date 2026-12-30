"""The issue's meltano run help groups the options by function. Check grouping of the named switches under separate headings, ignoring heading text, presentation and additional switches."""
CASES = [
    (("--dry-run", "--full-refresh", "--refresh-catalog", "--run-id"), "--force"),
    (("--no-state-update", "--force", "--state-id-suffix", "--merge-state"), "--install"),
    (("--install", "--no-install", "--only-install"), "--dry-run"),
    (("--database-uri", "--help"), "--install"),
]

def probe(case):
    import click
    import re
    from meltano.cli.run import run
    options, outside = case
    ctx = click.Context(run, info_name="run", terminal_width=140, color=False)
    with ctx:
        help_text = click.unstyle(run.get_help(ctx))
    group = None
    found = {}
    for raw in help_text.splitlines():
        line = raw.strip(" \t│╭╮─")
        if not line:
            continue
        if line.endswith(":") and not line.startswith("-") or raw.lstrip().startswith("╭"):
            group = line
        elif line.startswith("-"):
            flag = re.match(r"(?:-\w,\s*)?(--[\w-]+)", line)
            if flag:
                found[flag[1]] = group
    groups = {found.get(x) for x in options}
    return [None not in groups, len(groups), found.get(outside) is not None and found[outside] not in groups], [True, 1, True]
