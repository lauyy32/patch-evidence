"""Issue 5914 and SubPagesRouter.refresh promise a rebuild including
when called from inside a child. Hold its default slot as event handlers
do, not a strong reference to the removed parent (nicegui/slot.py).
Only the reported RuntimeError is encoded. No browser or real network.
"""
CASES = [("card",), ("column",), ("row",), ("root",)]


def probe(case):
    import asyncio
    from nicegui import Client, ui

    kind, = case

    async def observe():
        slots = []
        client = Client(ui.page("/"))

        def build():
            if kind == "root":
                slots.append(ui.context.slot)
                ui.label("Page")
            else:
                with getattr(ui, kind)():
                    slots.append(ui.context.slot)
                    ui.label("Nested page")

        try:
            with client:
                ui.sub_pages({"/": build})
                with slots[0]:
                    try:
                        await ui.context.client.sub_pages_router.refresh()
                    except RuntimeError as exc:
                        if str(exc) != "The parent element this slot belongs to has been deleted.":
                            raise
                        return "deleted parent"
                return len(slots)
        finally:
            client.delete()

    return asyncio.run(observe()), 2
