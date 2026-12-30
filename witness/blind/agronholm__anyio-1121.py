"""Issue 1121 requires an interrupt during sleep to stop the test before
fixture cleanup can resume it. Use the asyncio TestRunner fixture protocol
with two pending finalizers or an ordinary uninterrupted yield as a control."""
CASES = [(True, 2), (False, 1)]

def probe(case):
    import asyncio
    from anyio import sleep
    from anyio._backends._asyncio import TestRunner
    cancel, count = case
    events = []

    async def fixture():
        yield
        await sleep(0)

    def interrupt():
        raise KeyboardInterrupt

    async def test():
        events.append("start")
        if cancel:
            asyncio.get_running_loop().call_soon(interrupt)
        await sleep(0)
        events.append("continued")

    try:
        with TestRunner() as runner:
            fixtures = [iter(runner.run_asyncgen_fixture(fixture, {})) for _ in range(count)]
            for it in fixtures:
                next(it)
            try:
                runner.run_test(test, {})
            except KeyboardInterrupt:
                events.append("interrupt")
            for it in reversed(fixtures):
                next(it, None)
    except KeyboardInterrupt:
        if "interrupt" not in events:
            events.append("interrupt")
    return events, ["start", "interrupt" if cancel else "continued"]
