"""Issue 2338 requires job Start and Duration with PostgreSQL datetimes.
jobs/index.html uses the API's UTC string 'now' for running jobs and a
database finish time for completed ones. Exercise both across a minute."""
CASES = [("running", "2026-05-02T10:32:58.750000+02:00", "2026-05-02T08:33:01.000000Z", 2250000),
         ("successful", "2026-05-02T10:32:59.875000", "2026-05-02T10:33:00.125000", 250000)]

def probe(case):
    import re
    from datetime import datetime, timedelta
    from pygeoapi.util import render_j2_template
    status, start, end, us = case
    job = dict(jobID="probe", processID="demo", started=datetime.fromisoformat(start),
               finished=None if status == "running" else datetime.fromisoformat(end),
               status=status, progress=50 if status == "running" else 100, message="")
    cfg = {"server":{"url":"","encoding":"utf-8","limits":{"default_items":10}},
           "metadata":{"identification":{"title":"jobs","description":"jobs","keywords":[]},"contact":{"email":""}}}
    data = {"jobs":{"jobs":[job],"links":[]}, "offset":0, "now":end}
    html = render_j2_template(cfg, {}, "jobs/index.html", data, "en")
    cells = [re.sub("<[^>]+>", "", s).strip() for s in re.findall(r"<td\b[^>]*>(.*?)</td>", html, re.S)]
    pos = cells.index("probe")
    return ["2026-05-02" in cells[pos+2], cells[pos+3]], [True, str(timedelta(microseconds=us))]
