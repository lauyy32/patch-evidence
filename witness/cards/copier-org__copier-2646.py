"""Issue 2646 concerns object cleanup across interrupted real Copier updates. The _vcs.clone path invokes Git commands and the issue requires interruption of the update. No subprocesses or externally killed jobs in this protocol. A stub lifecycle would not test cleanup of an interrupted clone."""
CASES = []
