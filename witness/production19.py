"""Compare pilot and target production postimages, without importing any project.

Run with python -B -S production19.py. Hash the canonical UTF-8 JSON array of
sorted [POSIX path, final text or null for deletion] pairs, omitting files
identical to the corresponding worker snapshot. A failed application is a
null digest, never a match. Compare digests only within the same issue.
"""
import hashlib
import json
import re
import tarfile
from collections import Counter
from pathlib import Path, PurePosixPath
from types import FunctionType

import worker


HERE = Path(__file__).resolve().parent


def encoded(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(name):
    return json.loads((HERE / name).read_bytes())


class Entry:
    def __init__(self, snapshot, name):
        self.snapshot = snapshot
        self.name = name

    def exists(self):
        return self.name in self.snapshot.files or self.name in self.snapshot.dirs

    def read_bytes(self):
        if self.name not in self.snapshot.files:
            raise FileNotFoundError(self.name)
        return self.snapshot.contents[self.name]


class Snapshot:
    def __init__(self):
        self.files = set()
        self.dirs = {PurePosixPath(".")}
        self.contents = {}

    def __truediv__(self, name):
        return Entry(self, PurePosixPath(name))

    @classmethod
    def load(cls, archive, needed):
        root = cls()
        # Match worker.base's extraction filter, but retain only touched bytes.
        with tarfile.open(archive, "r|gz") as stream:
            for m in stream:
                if not m.isfile() or "/" not in m.name:
                    continue
                rel = m.name.split("/", 1)[1]
                if not worker.safe(rel) or m.size > 3500000:
                    continue
                if re.search(r"\.(png|jpg|gif|pdf|zip|gz|whl|woff|mp4|mov|parquet|npy)$", rel, re.I):
                    continue
                name = PurePosixPath(rel)
                root.files.add(name)
                root.dirs.update(name.parents)
                if name in needed:
                    root.contents[name] = stream.extractfile(m).read()
        return root


def parser(root):
    # Use the worker's actual text parser with Linux path semantics on any host.
    return FunctionType(worker.apply.__code__, {
        "__builtins__": __builtins__,
        "re": re, "P": PurePosixPath, "ROOT": root, "safe": worker.safe,
    })


def postimage(root, apply, patch):
    try:
        files, _ = apply(patch)
        # Track the filesystem effects of worker.run's writes in memory only.
        changed = {}
        new_dirs = set()
        for rel, text in files.items():
            name = PurePosixPath(rel)
            if name in root.dirs or name in new_dirs:
                raise IsADirectoryError(rel)
            for parent in name.parents:
                if parent in changed:
                    if changed[parent] is not None:
                        raise NotADirectoryError(rel)
                elif parent in root.files:
                    raise NotADirectoryError(rel)
            if text is None:
                if name not in root.files or (name in changed and changed[name] is None):
                    raise FileNotFoundError(rel)
            else:
                new_dirs.update(name.parents)
            changed[name] = text
        rows = [(str(name), text) for name, text in changed.items()
                if text is None or root.contents.get(name) != text.encode()]
        return sha(encoded(sorted(rows)))
    except (OSError, ValueError):
        return None


def issue(key, group, totals):
    if not re.fullmatch(r"[\w.-]+", key):
        raise ValueError("invalid issue ID")
    pilots = [item["h"] for item in group["shadow"]]
    targets = [item["h"] for pool in group["target"].values() for item in pool]
    if len(set(pilots)) != len(pilots) or set(pilots).intersection(targets):
        raise ValueError("unexpected repeated pilot text")
    texts = {}
    needed = set()
    for h in sorted(set(pilots + targets)):
        if not re.fullmatch("[a-f0-9]{64}", h):
            raise ValueError("invalid patch ID")
        raw = (HERE / "diffs" / h).read_bytes()
        if sha(raw) != h:
            raise ValueError("changed patch " + h)
        # Same universal newline handling as execute.launch's read_text.
        patch = raw.decode().replace("\r\n", "\n").replace("\r", "\n")
        texts[h] = patch
        needed.update(PurePosixPath(rel) for rel in
                      re.findall(r"(?m)^(?:--- a/|\+\+\+ b/)([^\n\t]+)", patch))
    root = Snapshot.load(HERE / "src" / (key + ".tgz"), needed)
    apply = parser(root)
    images = {h: postimage(root, apply, patch) for h, patch in texts.items()}
    target_images = {images[h] for h in targets} - {None}
    valid = [images[h] for h in pilots if images[h] is not None]
    overlap = [d for d in valid if d in target_images]
    common = set(overlap)
    totals.update(tasks=1, tasks_hit=int(bool(common)), pilots=len(pilots),
                  pilots_applicable=len(valid), pilots_hit=len(overlap),
                  pilot_distinct=len(set(valid)), common_images=len(common),
                  targets=len(targets), target_patches=len(set(targets)),
                  targets_applicable=sum(images[h] is not None for h in targets),
                  target_patches_applicable=sum(images[h] is not None for h in set(targets)),
                  targets_hit=sum(images[h] in common for h in targets),
                  target_patches_hit=sum(images[h] in common for h in set(targets)),
                  pools=len(group["target"]),
                  pools_hit=sum(any(images[item["h"]] in common for item in pool)
                                for pool in group["target"].values()),
                  empty_images=sum(d == sha(b"[]") for d in images.values()))
    if common:
        print(key, "matched pilots", len(overlap), "/", len(pilots), flush=True)
    return images


def main():
    cohort, pools, base = map(read, ("cohort.json", "pools.json", "base19.json"))
    keys = sorted(k for k, task in cohort.items() if task["split"] == "test" and "F" in base[k])
    if len(keys) != 43:
        raise ValueError("unexpected number of qualifying issues")
    totals = Counter()
    result = {k: issue(k, pools[k], totals) for k in keys}
    output = encoded(result) + b"\n"
    (HERE / "production.json").write_bytes(output)
    print(json.dumps(dict(totals), sort_keys=True))
    print("production.json SHA-256", sha(output))


if __name__ == "__main__":
    main()
