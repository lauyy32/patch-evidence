"""The issue rules out accidental folder substrings in miner.detect_room.
An exact keyword still wins, and an unrelated folder should let the
documented filename fallback decide. No content scoring is needed."""
CASES = [("data/receipts/sample.ts", "sales"), ("metadata/sales.ts", "sales")]


def probe(case):
    from pathlib import Path
    from mempalace.miner import detect_room

    path, want = case
    root = Path("project")
    first = "metadata" if path.startswith("data/") else "data"
    rooms = [{"name": "records", "keywords": [first]},
             {"name": "sales", "keywords": ["receipts"]},
             {"name": "general", "keywords": []}]
    return detect_room(root / path, "", rooms, root), want
