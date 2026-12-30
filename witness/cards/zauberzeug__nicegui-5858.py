"""Issue 5858 requires public on_resize registration and preserved bell/data
delivery without spurious resize callbacks. Exercise ui.xterm and the
nicegui.testing user event API. Browser fit and its wire format are outside
this test; no terminal process or socket is opened.
"""
CASES = [("data", "a"), ("bell", None), ("data", "paste"), ("none", None)]


def probe(case):
    import asyncio
    import httpx
    from nicegui import Client, ui
    from nicegui.testing import User

    event, data = case

    async def observe():
        client = Client(ui.page("/"))
        calls = []
        try:
            with client:
                t = ui.xterm({"cols": 130, "rows": 40})
                if not callable(getattr(t, "on_resize", None)):
                    return "missing on_resize"
                t.on_resize(lambda e: calls.append(["resize", e.cols, e.rows]))
                t.on_bell(lambda e: calls.append(["bell", None]))
                t.on_data(lambda e: calls.append(["data", e.data]))
                if event != "none":
                    async with httpx.AsyncClient(trust_env=False) as http:
                        user = User(http)
                        user.client = client
                        user.find(ui.xterm).trigger(event, data)
                return calls
        finally:
            client.delete()

    return asyncio.run(observe()), [] if event == "none" else [[event, data]]
