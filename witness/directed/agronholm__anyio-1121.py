"""Issue 1121 forbids resuming a suspended test during asyncio fixture cleanup.
Use anyio._backends._asyncio.TestRunner with a local interrupt at an anyio.sleep
checkpoint. Exercise both a test and a setup coroutine before generator teardown.
"""
CASES = [("test",), ("fixture",)]

def probe(case):
    import asyncio
    import anyio
    from anyio._backends._asyncio import TestRunner
    events = []
    def stop():
        raise KeyboardInterrupt
    async def outer():
        yield
        await anyio.sleep(0)
        events.append("cleanup")
    async def work():
        asyncio.get_running_loop().call_soon(stop)
        await anyio.sleep(0)
        events.append("resumed")
    with TestRunner() as runner:
        holder = iter(runner.run_asyncgen_fixture(outer, {}))
        next(holder)
        run = runner.run_test if case[0] == "test" else runner.run_fixture
        try:
            run(work, {})
        except KeyboardInterrupt:
            events.append("interrupt")
        next(holder, None)
    return events, ["interrupt", "cleanup"]
