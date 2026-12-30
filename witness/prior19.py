"""Rebuild R19 exclusions from historical public data. Python 3.9+, no imports from projects.

Example: python -B prior19.py --project D:/patch-evidence --out .
Optional --archives D:/ checks local R1, R6–10, R16 and BEACON archive copies.
"""
import argparse
from collections import defaultdict
import base64
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def canonical(value):
    x = value.strip().lower()
    x = re.sub(r"^(?:.*github\.com[/:]|github:)", "", x)
    x = "/".join(x.split("/")[:2]).removesuffix(".git")
    if not re.fullmatch(r"[a-z0-9_.-]+/[a-z0-9_.-]+", x):
        raise ValueError(value)
    return x


def write_csv(path, columns, body):
    with path.open("w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(columns)
        out.writerows(body)


# Actual distribution repository links. --archives reconstructs these sets from manifests.
NPM16 = set("""iarna/iarna-toml js-joda/js-joda longtengdao/j-toml commonmark/commonmark.js
omichelsen/compare-versions date-fns/date-fns iamkun/dayjs orling/grapheme-splitter
flmnt/graphemer orisano/graphemesplit sunnyadn/js-toml moment/luxon markdown-it/markdown-it
markedjs/marked micromark/micromark moment/moment npm/node-semver reruin/semver-compare-lite
asamuzaK/semverParser squirrelchat/smol-toml binarymuse/toml-node cometkim/unicode-segmenter
grncdr/uri-template litejs/uri-template-lite geraintluff/uri-templates fxa/uritemplate-js
bramstein/url-template""".lower().split())
PY16 = set("""gisle/isoweek lepture/mistune mrabarnett/mrab-regex rbarrois/python-semanticversion
python-semver/python-semver hukkin/tomli""".split())
JAVA = {
    "12": "apache/commons-lang apache/commons-math jodaorg/joda-time jfree/jfreechart",
    "13": "apache/commons-cli apache/commons-codec apache/commons-compress apache/commons-csv google/gson fasterxml/jackson-core jhy/jsoup",
    "14": "apache/commons-jxpath fasterxml/jackson-databind fasterxml/jackson-dataformat-xml",
}


def check_archives(root, old):
    tables = [
        ("patch-decision/rubric_by_task.csv", 500, 12, False),
        ("patch-context/results/dev_candidates.csv", 20, 8, True),
        ("patch-context/results/test_candidates.csv", 69, 10, True),
        ("contrast-review/results/blind_tasks.csv", 1342, 12, True),
        ("behavior-proof/results/decisions.csv", 300, 70, True),
        ("patch-repeat/results/groups.csv", 96, 33, False),
        ("beacon-review/swe_tasks.csv", 120, 4, True),
    ]
    for filename, n, nr, repo in tables:
        table = rows(root/filename)
        repos = {canonical(x["repo"] if repo else x["task"].rsplit("-", 1)[0].replace("__", "/")) for x in table}
        assert len({x["task"] for x in table}) == n and len(repos) == nr
        assert repos <= old, (filename, repos-old)
        print(filename, n, nr, "covered by R18 prior")
    r16 = root/"round16"
    npm = set()
    for key in json.loads((r16/"package.json").read_bytes())["dependencies"]:
        pkg = json.loads((r16/"node_modules"/key/"package.json").read_bytes())
        link = pkg.get("repository", pkg.get("homepage"))
        npm.add(canonical(link["url"] if isinstance(link, dict) else link))
    assert npm == NPM16
    py, other = set(), []
    for path in (r16/"wheels").glob("*.whl"):
        with ZipFile(path) as z:
            meta = z.read(next(x for x in z.namelist() if x.endswith("/METADATA"))).decode()
        links = [line for line in meta.splitlines() if line.startswith(("Project-URL:", "Home-page:"))]
        github = [x for x in links if "github.com/" in x and "github.com/sponsors" not in x]
        if github:
            py.add(canonical(github[0]))
        else:
            other.extend(links)
    assert py == PY16 and len(other)==1 and "gitlab.linss.com/open-source/python/uri-template" in other[0]
    print("R16 manifests", len(npm), len(py), "plus one GitLab upstream")


def build(project, out, archives=None):
    tags = defaultdict(set)
    def block(name, values):
        for v in values:
            tags[canonical(v)].add(name)
    lines = (project/"scope/prior.txt").read_text(encoding="utf-8-sig").splitlines()
    assert len(lines)==127 and [x for x in lines if x.startswith("@")]==["@frawa/typed-json"]
    block("pre18", [x for x in lines if not x.startswith("@")])
    old = set(tags)
    if archives:
        check_archives(archives, old)
    block("05", (x["repo"] for x in rows(project/"results/candidates.csv")))
    for tag, names in JAVA.items():
        block(tag, names.split())
    for file, key in [("sources","repo"),("versions","upstream")]:
        block("15", (r[key] for r in rows(project/("contracts/"+file+".csv")) if "github.com/" in r[key]))
    block("16-js", NPM16)
    block("16-py", PY16)
    slot_file=project/"acceptance/slots.csv.gz.b64"
    plain=gzip.decompress(base64.b64decode(slot_file.read_bytes())).decode("utf-8-sig")
    block("17", (r["project"] for r in csv.DictReader(plain.splitlines())))
    scope = project/"scope"
    counts = []
    for batch, cohort, plans in [("primary","cohort",["dev","test"]),("external","multi_cohort",["multi"])]:
        table = rows(scope/(cohort+".csv"))
        by_key = {x["key"]:canonical(x["repo"]) for x in table}
        assert len(table)==len(by_key)
        block("18-"+batch+"-screened",by_key.values())
        counts.append((batch+"-screened",len(table),len(set(by_key.values()))))
        for plan in plans:
            keys={r["key"] for r in rows(scope/(plan+"_plan.csv"))}
            repos={by_key[k] for k in keys}
            block("18-"+plan,repos)
            counts.append((plan,len(keys),len(repos)))
        if batch=="external":
            valid={r["key"] for r in rows(scope/"other_answers.csv") if r["answer"] in {"0","1"}}
            assert valid<=keys
            scored={by_key[k] for k in valid}
            block("18-multi-scored",scored)
            counts.append(("multi-scored",len(valid),len(scored)))
    assert counts==[("primary-screened",619,135),("dev",139,37),("test",355,89),
                    ("external-screened",517,266),("multi",483,246),("multi-scored",480,244)]
    out.mkdir(parents=True,exist_ok=True)
    content = ("\n".join(sorted(tags))+"\n").encode()
    (out/"prior.txt").write_bytes(content)
    write_csv(out/"prior.csv", ["repo","sources"], ((r,"|".join(sorted(tags[r]))) for r in sorted(tags)))
    write_csv(out/"prior_counts.csv", ["stage","tasks","repositories"], counts)
    print(len(tags), "owner/repo keys", hashlib.sha256(content).hexdigest())


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--project",type=Path,default=Path(__file__).resolve().parents[1])
    cli.add_argument("--archives",type=Path)
    cli.add_argument("--out",type=Path,default=Path(__file__).resolve().parent)
    a=cli.parse_args()
    build(a.project,a.out,a.archives)
