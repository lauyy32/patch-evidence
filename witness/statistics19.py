"""Round 19 paired evaluation. Call compute(cohort, pools, picks, labels).

Rates and differences are fractions, not percentages. A comparison always
subtracts right from left. Input is in memory, and no files are opened here.
"""
from collections import Counter, defaultdict, namedtuple
from math import lcm
from random import Random


SEED = 1901
REDRAWS = 10_000
DIRECT_SYSTEM = "deepseek-v4-flash"
COMPARATORS = ("medoid", "vote_guide", "split", "first", "count_guide")
Row = namedtuple("Row", "task repo system choices outcomes")


def _rows(cohort, pools, picks, labels):
    tasks = sorted(k for k, v in cohort.items() if v["split"] == "test")
    if not tasks or set(tasks) != set(picks):
        raise ValueError("Expected exactly one prediction block per test task")
    rows, seen = [], set()
    by_hash, within_pool = defaultdict(list), defaultdict(list)
    methods = None
    for task in tasks:
        targets = pools[task]["target"]
        if not targets or set(targets) != set(picks[task]):
            raise ValueError(f"Incomplete or unexpected target systems for {task}")
        for system in sorted(targets):
            choices = picks[task][system]
            keys = set(choices) - {"direct"}
            if methods is None:
                methods = keys
            if keys != methods or not {"medoid", "guide"} <= keys:
                raise ValueError(f"Inconsistent method coverage for {task} {system}")
            if ("direct" in choices) != (system == DIRECT_SYSTEM):
                raise ValueError(f"Incorrect direct coverage for {task} {system}")
            outcomes = []
            for patch in targets[system]:
                trajectory = patch["t"]
                if trajectory in seen:
                    raise ValueError(f"Duplicated trajectory ID {trajectory}")
                seen.add(trajectory)
                value = labels.get(trajectory)
                if type(value) is not bool:
                    raise ValueError(f"Missing or non-boolean outcome for {trajectory}")
                outcomes.append(value)
                by_hash[task, patch["h"]].append(value)
                within_pool[task, system, patch["h"]].append(value)
            for method, index in choices.items():
                if type(index) is not int or not 0 <= index < len(outcomes):
                    raise ValueError(f"Invalid choice for {task} {system} {method}: {index!r}")
            rows.append(Row(task, cohort[task]["repo"], system, choices, outcomes))

    def repeats(groups):
        repeated = [g for g in groups.values() if len(g) > 1]
        return dict(groups=len(repeated), positions=sum(map(len, repeated)),
                    discordant_groups=sum(len(set(g)) > 1 for g in repeated))

    audit = dict(tasks=len(tasks), pools=len(rows), submissions=len(seen),
                 repos=len({r.repo for r in rows}), same_text_in_task=repeats(by_hash),
                 same_text_in_pool=repeats(within_pool),
                 pools_with_resolved=sum(any(r.outcomes) for r in rows),
                 mixed_pools=sum(any(r.outcomes) and not all(r.outcomes) for r in rows))
    return rows, audit


def _groups(rows, key):
    out = defaultdict(list)
    for row in rows:
        out[getattr(row, key)].append(row)
    return {k: out[k] for k in sorted(out)}


class _Draws:
    """One paired set of repository multiplicities for each support.

    A draw with a repeated repository repeats all its tasks. Total task
    count therefore varies by draw. Scale by its exact reciprocal before
    sorting. All bootstrap calculations use integers up to the final ratio.
    """
    def __init__(self, sizes):
        rng = Random(SEED)
        n = len(sizes)
        draws = []
        denominators = []
        for _ in range(REDRAWS):
            counts = [0] * n
            for _ in range(n):
                counts[rng.randrange(n)] += 1
            draws.append(counts)
            denominators.append(sum(c * size for c, size in zip(counts, sizes)))
        self.scale = lcm(*set(denominators))
        self.draws = [(counts, self.scale // d) for counts, d in zip(draws, denominators)]

    def interval(self, numerators, unit):
        terms = [(i, v) for i, v in enumerate(numerators) if v]
        if not terms:
            return [0.0, 0.0]
        values = sorted(factor * sum(counts[i] * v for i, v in terms)
                        for counts, factor in self.draws)

        def percentile(k):
            # Linear interpolation at (N - 1) * p, with p = k / 40.
            i, a = divmod((REDRAWS - 1) * k, 40)
            return ((40 - a) * values[i] + a * values[i + 1]) / (40 * self.scale * unit)

        return [percentile(1), percentile(39)]


def _rate(rows, method):
    by_task = _groups(rows, "task")
    unit = lcm(*(len(group) for group in by_task.values()))
    hits = [sum(r.outcomes[r.choices[method]] for r in group) for group in by_task.values()]
    numerator = sum(v * (unit // len(g)) for v, g in zip(hits, by_task.values()))
    return dict(tasks=len(by_task), pools=len(rows), repos=len({r.repo for r in rows}),
                resolved=sum(hits), macro=numerator / (unit * len(by_task)))


def _paired(rows, left, right, draws):
    by_repo = _groups(rows, "repo")
    sizes = Counter(r.task for r in rows)
    unit = lcm(*sizes.values())
    weights = {k: unit // n for k, n in sizes.items()}
    denominator = unit * len(sizes)

    def summary(group):
        a, b = _rate(group, left), _rate(group, right)
        delta = rescues = losses = changed = 0
        for r in group:
            i, j = r.choices[left], r.choices[right]
            d = r.outcomes[i] - r.outcomes[j]
            rescues += d > 0
            losses += d < 0
            changed += i != j
            delta += weights[r.task] * d
        # Within a single system there is only one pool per represented
        # task. Its own mean is unweighted, its contribution is weighted.
        local_delta = ((rescues - losses) / a["tasks"] if len(group) == a["tasks"]
                       else delta / (a["tasks"] * unit))
        return delta, dict(tasks=a["tasks"], pools=a["pools"], repos=a["repos"],
                           left_macro=a["macro"], right_macro=b["macro"], delta=local_delta,
                           left_resolved=a["resolved"], right_resolved=b["resolved"],
                           rescues=rescues, losses=losses, changed=changed,
                           both_resolved=b["resolved"] - losses,
                           both_unresolved=len(group) - b["resolved"] - rescues,
                           contribution=delta / denominator)

    total, stats = summary(rows)
    contributions, repo_stats, leave_out = [], {}, []
    for repo, group in by_repo.items():
        num, entry = summary(group)
        contributions.append(num)
        if len(by_repo) > 1:
            entry["loo_delta"] = (total - num) / (unit * (len(sizes) - entry["tasks"]))
            leave_out.append(entry["loo_delta"])
        repo_stats[repo] = entry

    stats.update(left=left, right=right, by_repo=repo_stats,
                 by_system={s: summary(g)[1] for s, g in _groups(rows, "system").items()},
                 positive_repos=sum(n > 0 for n in contributions),
                 negative_repos=sum(n < 0 for n in contributions),
                 zero_repos=contributions.count(0),
                 loo_min=min(leave_out, default=None), loo_max=max(leave_out, default=None),
                 ci95=draws.interval(contributions, unit))
    return stats


def compute(cohort, pools, picks, labels):
    """Evaluate locked positions, preserving repeats and task-balanced weights.

    methods[name] summarizes absolute rates. vs_medoid[name] compares name
    to medoid, and guide_vs[name] compares guide to name. Direct comparisons
    use only the common pools. Group contributions sum to the paired delta
    within either decomposition. The two exposure levels in audit that need
    observations (contrast and certificate) cannot be inferred from labels.
    """
    rows, audit = _rows(cohort, pools, picks, labels)
    names = sorted(set().union(*(r.choices for r in rows)))
    methods, draws, vs_medoid, guide_vs = {}, {}, {}, {}
    for name in names:
        matched = [r for r in rows if name in r.choices]
        methods[name] = _rate(matched, name)
        for key in ("system", "repo"):
            methods[name]["by_" + key] = {k: _rate(group, name)
                                          for k, group in _groups(matched, key).items()}
        support = tuple((repo, len({r.task for r in g}))
                        for repo, g in _groups(matched, "repo").items())
        if support not in draws:
            draws[support] = _Draws([n for _, n in support])
        if name != "medoid":
            vs_medoid[name] = _paired(matched, name, "medoid", draws[support])
        if name not in ("guide", "medoid"):
            guide_vs[name] = _paired(matched, "guide", name, draws[support])
    guide_vs["medoid"] = vs_medoid["guide"]
    prior_wrong = [r for r in rows if not r.outcomes[r.choices["medoid"]]]
    audit.update(prior_wrong=len(prior_wrong),
                 prior_wrong_with_resolved_alternative=sum(any(r.outcomes) for r in prior_wrong))
    checks = {}
    for name in COMPARATORS:
        entry = guide_vs.get(name)
        checks[name] = (entry is not None and entry["ci95"][0] > 0
                        and entry["loo_min"] is not None and entry["loo_min"] > 0)
    return dict(methods=methods, vs_medoid=vs_medoid, guide_vs=guide_vs,
                criteria=dict(by_comparator=checks, all_five=all(checks.values())),
                bootstrap=dict(seed=SEED, redraws=REDRAWS, cluster="repo",
                               quantile="linear", order="sorted repository names"),
                audit=audit)
