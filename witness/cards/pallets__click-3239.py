"""The issue specifies the Click 8.2 truth table for a negative boolean
flag. Exercise src/click/core.py Option through a command invocation.
Only explicit boolean defaults, no strings or environment overrides."""
CASES=[(False,True,0,True),(False,True,1,False),(False,True,2,False),
       (False,False,0,False),(False,False,1,False),(True,False,0,False),
       (True,False,1,True),(True,True,0,True)]
def probe(case):
    import click
    flag,default,n,want=case
    @click.command("foo")
    @click.option("--without-xyz","enable_xyz",flag_value=flag,default=default,show_default=True)
    def foo(enable_xyz):
        return enable_xyz
    result=foo.main(args=["--without-xyz"]*n,standalone_mode=False)
    return [type(result).__name__,result],["bool",want]
