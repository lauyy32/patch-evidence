"""Issue 909 specifies a public PlaylistSortOrder enum in models.content.enums.
Verify reverse lookup and distinct members for voting versus manual order
and for the two opposite chronological orders. No live playlist edits.
"""
CASES = [(6, "TOP_VOTED", 0, "MANUAL"), (1, "NEWEST_FIRST", 2, "NEWEST_LAST")]

def probe(case):
    from enum import Enum
    from ytmusicapi.models.content import enums
    x, a, y, b = case
    cls = getattr(enums, "PlaylistSortOrder", None)
    expected = [a, b, True]
    if not isinstance(cls, type) or not issubclass(cls, Enum):
        return None, expected
    members = {item.value: item for item in cls}
    if x not in members or y not in members:
        return None, expected
    return [cls(x).name, cls(y).name, cls[a] is not cls[b]], expected
