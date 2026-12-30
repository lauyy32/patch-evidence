"""The issue's public interface specifies PlaylistSortOrder in models.content.enums.
Check the exported enumeration only. Live collaborative playlist continuations
and networked editing are outside this offline witness."""
CASES = [("TOP_VOTED", 6), ("MANUAL", 0), ("NEWEST_FIRST", 1), ("NEWEST_LAST", 2)]
def probe(case):
    from ytmusicapi.models.content import enums
    from enum import Enum
    key, value = case
    cls = getattr(enums, "PlaylistSortOrder", None)
    member = getattr(cls, key, None)
    return (member.value if isinstance(member, Enum) else None), value
