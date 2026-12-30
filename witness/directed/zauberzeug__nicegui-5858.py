"""Issue 5858 requires integer resize dimensions and unchanged data and
bell callbacks. xterm.js forwards onResize as resize. Use User.trigger
for two successive client sizes and interleaved non-resize events. Excludes
browser layout, PTY operations and any assumptions about fit's return.
"""
CASES = [([["resize", 91, 28], ["resize", 111, 28]],),
         ([["data", "test"], ["resize", 130, 33], ["bell", None]],)]


def probe(case):
    import asyncio
    import httpx
    from nicegui import Client, ui
    from nicegui.testing import User

    sequence, = case

    async def observe():
        client = Client(ui.page("/"))
        calls = []
        try:
            with client:
                term = ui.xterm({"cols": 130, "rows": 40})
                if not callable(getattr(term, "on_resize", None)):
                    return "missing on_resize"

                def record(event):
                    if type(event.cols) is int and type(event.rows) is int:
                        calls.append(["resize", event.cols, event.rows])
                    else:
                        calls.append(["invalid dimensions"])

                term.on_resize(record)
                term.on_bell(lambda e: calls.append(["bell", None]))
                term.on_data(lambda e: calls.append(["data", e.data]))
                async with httpx.AsyncClient(trust_env=False) as http:
                    user = User(http)
                    user.client = client
                    for kind, *args in sequence:
                        data = dict(zip(("cols", "rows"), args)) if kind == "resize" else args[0]
                        user.find(ui.xterm).trigger(kind, data)
                return calls
        finally:
            client.delete()

    return asyncio.run(observe()), sequence
