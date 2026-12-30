"""The issue expects exact room tokens not accidental embedded fragments.
mempalace/miner.py detect_room prioritizes path segments, then filename
and content, then general. Keep content empty and use unambiguous paths."""
CASES=[("views/billing-page/src/Foo.test.tsx","billing-page"),
       ("data/interviews/index.ts","interviews"),
       ("views/Foo.ts","general"),("views/interviews/Foo.ts","interviews"),
       ("VIEWS/BILLING-PAGE/Foo.ts","billing-page"),
       ("billing-page/interviews/Foo.ts","billing-page")]
def probe(case):
    from mempalace.miner import detect_room
    from pathlib import Path
    path,expected=case
    rooms=[{"name":n,"keywords":[n]} for n in ("billing-page","interviews")]
    rooms.append({"name":"general","keywords":[]})
    root=Path("project")
    return detect_room(root/path,"",rooms,root),expected
