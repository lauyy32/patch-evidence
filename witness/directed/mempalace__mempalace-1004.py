"""The issue rejects accidental substring matches in detect_room's folder pass.
Reverse the example: a short keyword embedded in a longer word should not
steal a later exact room. Preserve case-insensitive exact keyword routing."""
CASES = [("interviews/billing-page/main.py", "billing-page"),
         ("VIEWS/billing-page/main.py", "frontend")]

def probe(case):
    from pathlib import Path
    from mempalace.miner import detect_room
    path, want = case
    root = Path("demo")
    rooms = [{"name": "frontend", "keywords": ["views"]},
             {"name": "billing-page", "keywords": []},
             {"name": "general", "keywords": []}]
    return detect_room(root / path, "", rooms, root), want
