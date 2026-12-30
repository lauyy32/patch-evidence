"""Issue 2338 requires Start and Duration in the HTML job table, including timezone-aware and naive DB dates. Use render_j2_template at the jobs/index.html boundary with completed-job records shaped as in pygeoapi/api/processes.get_jobs. No live DB or exact timezone display rule."""
CASES = [("+02:00",7), ("",15), ("+00:00",21), ("-03:00",34)]

def probe(case):
    from datetime import datetime, timedelta
    from pygeoapi.util import render_j2_template
    import re
    suffix, seconds = case
    started = datetime.fromisoformat("2026-04-27T12:17:46.736341"+suffix)
    job = dict(jobID="sample",processID="test",started=started,finished=started+timedelta(seconds=seconds),
               progress=100,status="successful",message="done")
    config = {"server":{"url":"","encoding":"utf-8","limits":{"default_items":10}},
              "metadata":{"identification":{"title":"jobs","description":"jobs","keywords":[]},"contact":{"email":""}}}
    data = {"jobs":{"jobs":[job],"links":[]},"offset":0}
    html = render_j2_template(config, {}, "jobs/index.html", data, "en")
    cells = [re.sub("<[^>]+>", "", v).strip() for v in re.findall(r"<td\b[^>]*>(.*?)</td>", html, re.S)]
    i = cells.index("sample")
    return ["2026" in cells[i+2], cells[i+3]], [True, str(timedelta(seconds=seconds))]
