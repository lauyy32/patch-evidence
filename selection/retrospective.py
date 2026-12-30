"""Post-hoc round 19 replay. Uses only committed observations, never executes patches."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


HERE = Path(__file__).resolve().parent
WITNESS = HERE.parent / "witness"
OUTPUT = HERE / "retrospective.json"


def load(name, lock):
    raw = (WITNESS / (name + ".json")).read_bytes()
    expected = json.loads((WITNESS / (lock + ".lock")).read_bytes())
    if hashlib.sha256(raw).hexdigest() != expected[name + ".json"]:
        raise ValueError("Frozen input changed: " + name)
    return json.loads(raw)


def directed(a, b):
    return a[0] == "F" and b[0] == "P" and a[1] != b[1]


def select(method, order, cases, read, early):
    """Consume whole two-order runs. Order is the frozen tie-break; no labels."""
    if not cases:
        return order[0]
    chosen = order[0]
    best = -1
    for i in order:
        row = read(i)
        if method == "count_guide":
            score = sum(row[j][0] == "P" for j in cases)
            if score > best:
                chosen, best = i, score
            if early and best == len(cases):
                break
        elif i == order[0]:
            prior = row
            if early and all(prior[j][0] != "F" for j in cases):
                break
        elif (chosen == order[0] and all(row[j][0] == "P" for j in cases)
              and any(directed(prior[j], row[j]) for j in cases)):
            chosen = i
            if early:
                break
    return chosen


def replay(plans, pools, obs, picks):
    base = sum(bool(x) for x in load("base19", "design").values())
    pilot = sum(map(len, load("pilot", "plan").values()))
    report = {"base": base, "pilot": pilot}
    for method in ("guide", "count_guide"):
        totals = Counter()
        for task, group in plans.items():
            costs = []
            for early in (False, True):
                seen = set()
                for system, plan in group.items():
                    pool = pools[task]["target"][system]

                    def read(i):
                        key = pool[i]["h"]
                        seen.add(key)
                        return obs[task][key]

                    choice = select(method, plan["rank"], plan["sets"]["guide"], read, early)
                    if choice != picks[task][system][method]:
                        raise ValueError((method, task, system, early, choice))
                    if early:
                        totals["verified_pools"] += 1
                if not early and seen != set(obs[task]):
                    raise ValueError("Incomplete full replay for " + task)
                costs.append(len(seen))
            full, stopped = costs
            totals["full_target"] += full
            totals["early_target"] += stopped
            totals["tasks_with_savings"] += int(stopped < full)
        totals["saved"] = totals["full_target"] - totals["early_target"]
        for mode in ("full", "early"):
            totals[mode + "_including_fixed"] = base + pilot + totals[mode + "_target"]
        report[method] = dict(totals)
    return report


def evaluate():
    plans = load("plans", "plan")
    pools = load("pools", "design")
    obs = load("obs", "pred")
    picks = load("picks", "pred")
    budget = replay(plans, pools, obs, picks)
    extra = load("extra_obs", "extra")
    labels = load("labels", "results")
    main, patterns, panel = Counter(), Counter(), Counter()
    missed = {}
    for task, group in plans.items():
        for system, plan in group.items():
            pool = pools[task]["target"][system]
            y = [labels[p["t"]] for p in pool]
            winners = [i for i, value in enumerate(y) if value]
            choice = picks[task][system]
            old = choice["medoid"]
            cases = plan["sets"]["guide"]
            hashes = [p["h"] for p in pool]
            if winners and not y[old]:
                main["recoverable"] += 1
                if cases:
                    main["executed"] += 1
                    rows = [obs[task][h] for h in hashes]
                    pairs = [(rows[old][j], rows[i][j]) for i in winners for j in cases]
                    known = [(a, b) for a, b in pairs if "?" not in (a[0], b[0])]
                    if not any(a[1] != b[1] for a, b in known):
                        main["no_winning_contrast"] += 1
                        pattern = ("".join(rows[old][j][0] for j in cases)
                                   if len(known) == len(pairs) else "incomplete")
                        patterns[pattern] += 1
                        if pattern == "PP":
                            if not all(a[0] == b[0] == "P" for a, b in known):
                                raise ValueError("Same observation but different status")
                            main["pp_both_traced"] += any(a[2] and b[2] for a, b in known)
                            main["pp_entire_pool_passed"] += all(
                                row[j][0] == "P" for row in rows for j in cases)
            if "direct" not in choice:
                continue
            code = choice["direct"]
            panel["pools"] += 1
            panel["any_winner"] += bool(winners)
            panel["direct_passed"] += y[code]
            if not winners or y[code]:
                continue
            banks = {"primary": obs[task], **{a: data[task][1] for a, data in extra.items()}}
            evidence = {}
            for name, bank in banks.items():
                js = plan["sets"]["all"] if name == "primary" else [0, 1]
                if not bank:
                    evidence[name] = None
                    continue
                rows = [bank[h] for h in hashes]
                evidence[name] = {
                    "states": ["".join(row[j][0] for j in js) for row in rows],
                    "winning_F_to_P": any(directed(rows[code][j], rows[i][j])
                                          for i in winners for j in js),
                }
            panel["recoverable"] += 1
            panel["with_winning_F_to_P"] += any(v and v["winning_F_to_P"] for v in evidence.values())
            missed[task] = {"direct": code, "winners": winners, "banks": evidence}
    return {"whole_patch_replay": budget, "medoid": dict(main),
            "no_contrast_patterns": dict(patterns), "direct": dict(panel),
            "direct_recoverable_pools": missed}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Regenerate the local summary")
    args = parser.parse_args()
    result = (json.dumps(evaluate(), sort_keys=True, indent=2) + "\n").encode()
    if args.write:
        OUTPUT.write_bytes(result)
    if OUTPUT.read_bytes() != result:
        raise SystemExit("Unexpected retrospective result")
    print("OK: round 19 post-hoc opportunity and whole-patch replays")
