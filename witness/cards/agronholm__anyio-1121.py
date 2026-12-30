"""Issue 1121 says fixture teardown must not resume an interrupted asyncio test. Use anyio._backends._asyncio.TestRunner as in its pytest plugin. Schedule a local callback raising KeyboardInterrupt without signals, processes or wall-clock timing."""
CASES = [(1,), (2,), (3,)]

def probe(case):
    import asyncio
    from anyio._backends._asyncio import TestRunner
    events = []
    def interrupt():
        raise KeyboardInterrupt
    async def fixture():
        yield
    async def test():
        for _ in range(case[0]):
            await asyncio.sleep(0)
        asyncio.get_running_loop().call_soon(interrupt)
        await asyncio.sleep(0)
        events.append("resumed")
    try:
        with TestRunner() as runner:
            setup = iter(runner.run_asyncgen_fixture(fixture, {}))
            next(setup)
            try:
                runner.run_test(test, {})
            except KeyboardInterrupt:
                events.append("interrupted")
            next(setup, None)
    except KeyboardInterrupt:
        if not events:
            events.append("interrupted")
    return events, ["interrupted"]
