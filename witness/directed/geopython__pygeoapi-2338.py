"""Issue 2338 requires visible Start and Duration for PostgreSQL job rows.
Feed PostgreSQLManager.get_jobs through the jobs/index.html filters so a fix in
either layer counts. Cover the running ISO clock and a completed naive row.
"""
CASES = [("running", "2026-04-27T12:00:00+02:00", "2026-04-27T10:00:09Z", "0:00:09"),
         ("successful", "2026-04-27T23:59:59.750000", "2026-04-28T00:00:01", "0:00:01.250000")]

def probe(case):
    from datetime import datetime
    from types import SimpleNamespace
    from unittest.mock import patch
    from pygeoapi.process.manager import postgresql
    from pygeoapi.util import format_datetime, format_duration
    status, start, end, duration = case
    row = SimpleNamespace(identifier="test", status=status,
                          started=datetime.fromisoformat(start),
                          finished=None if status == "running" else datetime.fromisoformat(end))
    manager = postgresql.PostgreSQLManager.__new__(postgresql.PostgreSQLManager)
    manager._engine = None
    manager.table_model = SimpleNamespace
    with patch.object(postgresql, "Session") as session:
        db = session.return_value.__enter__.return_value
        db.query.return_value.all.return_value = [row]
        job = manager.get_jobs()["jobs"][0]
    stop = end if status == "running" else job["finished"]
    return ["2026-04-27" in format_datetime(job["started"]),
            format_duration(job["started"], stop)], [True, duration]
