"""Check the published follow-up, optionally against the archived JVM traces and regrades."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

from audit import equal, get, traces

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
METHODS = "Pair Diff Diverse Amplify NoPrefix Relation Fresh Local Uniform".split()
BUDGETS = ("0", "4", "12", "24")
PANELS = ("fixed", "rebuilt")
FIELDS = ("seed_candidate", "comparable", "float_values", "different", "within")


def load(path):
    return json.loads(path.read_bytes())


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def indexed(path, key):
    records = read_csv(path)
    result = {r[key]: r for r in records}
    assert len(records) == len(result), path
    return result


def project_traces(source):
    """Count original, untransformed seeds, including those outside the shared prefix."""
    for name in ("protocol.lock", "prediction.lock"):
        lock = HERE.parent / name
        assert lock.read_bytes() == (source / name).read_bytes(), name
        for path, digest in load(lock).items():
            assert hashlib.sha256((source / path).read_bytes()).hexdigest() == digest, path

    data = source / "data"
    index, bank = load(data / "index.json"), load(data / "bank.json")
    rebuilt = load(source / "audit13/cold/data/rebuilt-bank.json")
    records = []
    for i, tasks in enumerate(load(data / "batches.json")):
        control = traces(source / f"archive/control{i}.gz")
        candidates = traces(source / f"archive/blind{i}.gz")
        for task in tasks:
            counts = Counter()
            for seed, mode in bank[task]:
                if mode != 0:
                    continue
                key = (seed, mode)
                ref = get(task, "fix", key, control)
                assert ref and ref[1] == "ok"
                for arm in index[task]["arms"]:
                    counts["seed_candidate"] += 1
                    observed = get(task, arm, key, candidates)
                    if not observed or observed[1] != "ok":
                        continue
                    counts["comparable"] += 1
                    for site in ref[2].keys() & observed[2].keys():
                        a, b = ref[2][site], observed[2][site]
                        if a.startswith("F") and b.startswith("F"):
                            counts["float_values"] += 1
                            if a != b:
                                counts["different"] += 1
                                counts["within"] += int(equal(a, b))
            records.append(dict(task=task, rebuilt_inputs=len(rebuilt[task]),
                                **{k: counts[k] for k in FIELDS}))
        del control, candidates
    return sorted(records, key=lambda r: r["task"])


def project_regrades(source, decisions):
    """Retain every verdict and the Pair coverage and valid counts at budget +12."""
    records = []
    for panel in PANELS:
        raw = read_csv(source / "audit13" / panel / "regrade.csv")
        lookup = {(r["arm"], r["method"], r["n"]): r for r in raw}
        assert len(lookup) == len(raw) == len(decisions) * len(METHODS) * len(BUDGETS)
        for arm, original in sorted(decisions.items()):
            record = dict(panel=panel, arm=arm)
            for method in METHODS:
                part = [lookup[arm, method, n] for n in BUDGETS]
                assert all((r["task"], r["label"]) == (original["task"], original["correct"])
                           for r in part)
                assert "".join(r["old"] for r in part) == original[method]
                record[method] = "".join(r["reject"] for r in part)
            primary = lookup[arm, "Pair", "12"]
            record.update(pair_covered=primary["covered"], pair_valid=primary["valid"])
            records.append(record)
    return records


def compare_or_export(name, records, destination):
    if destination:
        with (destination / name).open("x", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=records[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)
    else:
        expected = [{k: str(v) for k, v in row.items()} for row in records]
        assert read_csv(HERE / name) == expected, name


def verify(directory, decisions):
    design = indexed(RESULTS / "design.csv", "task")
    counts = Counter(r["task"] for r in decisions.values())
    observed = indexed(directory / "observability.csv", "task")
    assert set(design) == set(counts) == set(observed) and len(counts) == 68
    assert len(decisions) == 422 and sum(int(d["seeds"]) for d in design.values()) == 5257
    drift = {}
    for task, d in design.items():
        row = observed[task]
        assert int(row["seed_candidate"]) == counts[task] * int(d["seeds"]), task
        assert 0 <= int(row["comparable"]) <= int(row["seed_candidate"])
        assert 0 <= int(row["within"]) <= int(row["different"]) <= int(row["float_values"])
        shift = int(row["rebuilt_inputs"]) - int(d["initial"]) - int(d["extra"])
        if shift:
            drift[task] = shift
    assert drift == {"Compress-4": -50, "JacksonCore-11": 8}
    assert sum(int(r["rebuilt_inputs"]) for r in observed.values()) == 54462
    total = {k: sum(int(r[k]) for r in observed.values()) for k in FIELDS}
    weak = load(HERE / "weak-count.json")
    assert total == {k: weak.get(k, 0) for k in FIELDS}
    assert tuple(total.values()) == (39148, 38956, 4, 0, 0)
    assert int(observed["JacksonCore-9"]["float_values"]) == 4
    print("Seed-candidate pairs, stable normal, float pairs, different, within:", *total.values())

    regrades = read_csv(directory / "regrades.csv")
    assert len(regrades) == len(decisions) * len(PANELS)
    summary = {r["method"]: r for r in read_csv(RESULTS / "summary.csv") if r["budget"] == "12"}
    for panel in PANELS:
        report = load(HERE / panel / "result.json")
        subset = [r for r in regrades if r["panel"] == panel]
        assert len(subset) == len(decisions) and {r["arm"] for r in subset} == set(decisions)
        checks = 0
        for r in subset:
            original = decisions[r["arm"]]
            for method in METHODS:
                assert len(r[method]) == 4 and set(r[method]) <= {"0", "1"}
                assert r[method] == original[method], (panel, r["arm"], method)
                checks += len(r[method])
            assert r["pair_covered"] in ("0", "1")
            assert 0 <= int(r["pair_valid"]) <= int(original["slots12"])
        assert report["total_changed"] == 0 and not report["signals"]
        expected = {"fixed": (380, 7490), "rebuilt": (389, 7517)}
        assert (report["Pair"]["covered"], report["Pair"]["valid"]) == expected[panel]
        for method in METHODS:
            for field in ("TP", "FP"):
                assert report[method][field] == int(summary[method][field])
        for field in ("covered", "valid"):
            assert sum(int(r["pair_" + field]) for r in subset) == report["Pair"][field]
        print(panel, checks, "verdicts unchanged. Pair covered / valid:",
              report["Pair"]["covered"], report["Pair"]["valid"])

    replay = load(HERE / "replay-check.json")
    for name in ("protocol.lock", "prediction.lock"):
        assert replay.pop(name) == len(load(HERE.parent / name))
    assert len(replay) == 8 and all(value is True for value in replay.values())
    independent = load(HERE / "independent.json")
    assert independent["counts"] == dict(control_rows=246060, blind_rows=937822, unstable=539,
                                        decisions_independent=13504, full_pool_decisions=422)
    repeat = load(HERE / "repeat-check.json")
    for group in ("control", "candidate", "binary"):
        assert set(repeat[group]) == {str(i) for i in range(10)}
        assert all(r["old_only"] == r["new_only"] == 0 for r in repeat[group].values())
    assert not any(r["changed"] for r in repeat["binary"].values())
    assert not repeat["differences"] and repeat["dev_identical"]
    assert sum(r["changed"] for r in repeat["candidate"].values()) == 900
    assert sum(r["changed"] for r in repeat["control"].values()) == 1007
    assert sum(r["same_stable"] for r in repeat["stable"].values()) == 468372
    assert sum(r.get("both_missing", 0) for r in repeat["stable"].values()) == 539
    for method, hits in zip(METHODS[:3], (40, 50, 49)):
        row = repeat["main"]["original-" + method]
        assert row["TP"] == int(summary[method]["TP"]) == hits + 9
        assert independent["main"][method]["unreached_rejection"] == 9
        assert row == repeat["main"]["repeat-" + method]
        assert row["hit_TP"] == hits and row["FP"] == row["hit_FP"] == 2
    print("Checked archived repeat counts and the post-hoc class-entry sensitivity table.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions are required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="original behavior-amplification directory")
    parser.add_argument("--export", type=Path, help="write both tables to an empty directory")
    args = parser.parse_args()
    if args.export and not args.source:
        parser.error("--export requires --source")
    if args.export:
        args.export.mkdir(parents=True, exist_ok=True)
    decisions = indexed(RESULTS / "decisions.csv", "arm")
    if args.source:
        compare_or_export("observability.csv", project_traces(args.source), args.export)
        compare_or_export("regrades.csv", project_regrades(args.source, decisions), args.export)
    verify(args.export or HERE, decisions)
