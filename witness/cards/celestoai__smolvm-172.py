"""Issue 172 specifies standalone Linux setup CLI options. Test smolvm.cli.main.build_parser on the public option tokens only, without invoking installation, host checks or command callbacks. Does not judge provisioning effects."""
CASES = [("--for-bake",), ("--assets-dir",), ("--firecracker-version","1.10.1")]

def probe(case):
    from smolvm.cli.main import build_parser
    import contextlib, io
    parser = build_parser()
    with contextlib.redirect_stderr(io.StringIO()):
        try:
            ns = parser.parse_args(["setup", *case])
        except SystemExit as exc:
            return exc.code, 0
    return ns.command, "setup"
