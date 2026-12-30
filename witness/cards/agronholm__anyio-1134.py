"""Issue 1134 requires a real worker process launched from a non-.py entry point, relying on the worker's own __main__ and import machinery. A direct import in the current interpreter cannot establish that contract under the no-process protocol."""
CASES = []
