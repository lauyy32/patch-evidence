"""Issue 5858 requires integer fitted dimensions and isolated bell/data events.
xterm.js forwards onResize as resize, and dist/index.js emits {cols, rows}.
Simulate those events via User.trigger to check successive sizes and event
separation. Browser layout and fit itself are outside this offline check.
"""
CASES = [
    ([("resize", 91, 26), ("resize", 112, 31)],),
    ([("bell",), ("resize", 88, 33), ("data", "ok")],),
]

def probe(case):
    import asyncio
    import httpx
    from nicegui import Client, ui
    from nicegui.testing import User

    events, = case
    expected = [list(event) for event in events]

    async def observe():
        client = Client(ui.page("/"))
        calls = []
        try:
            with client:
                terminal = ui.xterm({"cols": 80, "rows": 24})
                if not callable(getattr(terminal, "on_resize", None)):
                    return "missing on_resize"

                def resized(event):
                    if type(event.cols) is int and type(event.rows) is int:
                        calls.append(["resize", event.cols, event.rows])
                    else:
                        calls.append(["noninteger"])

                terminal.on_resize(resized)
                terminal.on_bell(lambda e: calls.append(["bell"]))
                terminal.on_data(lambda e: calls.append(["data", e.data]))
                async with httpx.AsyncClient(trust_env=False) as http:
                    user = User(http)
                    user.client = client
                    element = user.find(ui.xterm)
                    for kind, *args in events:
                        if kind == "resize":
                            element.trigger(kind, {"cols": args[0], "rows": args[1]})
                        else:
                            element.trigger(kind, *args)
                return calls
        finally:
            client.delete()

    return asyncio.run(observe()), expected
