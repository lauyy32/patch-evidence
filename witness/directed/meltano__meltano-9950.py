"""Issue 9950 groups the visible meltano.cli.run switches by purpose.
Inspect Click help at two widths, checking generated help alongside the database
option and the three installation choices. Ignore heading names and hidden flags.
"""
CASES = [(96, ["--database-uri", "--help"], ["--install", "--only-install", "--no-install"]),
         (138, ["--force", "--no-state-update", "--state-id-suffix"], ["--dry-run", "--run-id", "--full-refresh"])]

def probe(case):
    import re
    import click
    from meltano.cli.run import run
    width, left, right = case
    with click.Context(run, info_name="run", terminal_width=width, color=False) as ctx:
        rendered = click.unstyle(run.get_help(ctx))
    seen = {key: [] for key in left + right}
    group = 0
    for raw in rendered.splitlines():
        line = raw.strip(" \t│╭╮─")
        if raw.lstrip().startswith("╭") or (line.endswith(":") and not line.startswith("-")):
            group += 1
        elif line.startswith("-"):
            match = re.search(r"--[\w-]+", line)
            if match and match.group() in seen:
                seen[match.group()].append(group)
    def single(keys):
        values = [seen[key] for key in keys]
        return (all(len(v) == 1 and v[0] > 0 for v in values)
                and all(v == values[0] for v in values))
    return [single(left), single(right), seen[left[0]] != seen[right[0]]], [True]*3
