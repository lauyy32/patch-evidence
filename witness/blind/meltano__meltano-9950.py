"""Issue 9950 groups meltano run switches by purpose. Check all four
categories at narrow and wide Click help widths, ignoring titles and order.
Use the visible options of cli/run.py and omit its hidden --merge-state."""
CASES = [(72, "--run-id", "--force", "--only-install", "--help"),
         (130, "--refresh-catalog", "--state-id-suffix", "--no-install", "--database-uri")]

def probe(case):
    import click
    import re
    from meltano.cli.run import run
    width, *options = case
    with click.Context(run, info_name="run", terminal_width=width, color=False) as ctx:
        help_text = click.unstyle(run.get_help(ctx))
    groups = {}
    section = None
    for number, raw in enumerate(help_text.splitlines()):
        line = raw.strip(" \t│╭╮─")
        if not line:
            continue
        match = re.match(r"(?:-\w,?\s+)?(--[\w-]+)\b", line)
        if match:
            groups[match.group(1)] = section
        elif raw.lstrip().startswith("╭") or (line.endswith(":") and not raw[:1].isspace()):
            section = number
    anchors = ["--dry-run", "--no-state-update", "--install", "--database-uri"]
    assigned = [groups.get(x) for x in options]
    matches = [group is not None and group == groups.get(anchor) for group, anchor in zip(assigned, anchors)]
    return [matches, len(set(assigned))], [[True]*4, 4]
