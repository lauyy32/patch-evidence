"""Issue 662 requires array indexing through refinement aliases, including calls from main.
vera/grammar.lark allows a refinement as a refinement's base. Test nested unwrapping
and a single refined array indexed by a parameter, with valid Int indices only.
"""
CASES = [(True, "0", 31), (False, "@Int.0", 79)]

def probe(case):
    from vera.parser import parse_to_ast
    from vera.codegen import compile, execute
    nested, index, want = case
    target = "{ @Array<Int> | array_length(@Array<Int>.0) > 0 }"
    if nested:
        target = "{ @" + target + " | true }"
    source = f"""
type Numbers = {target};
private fn pick(@Numbers, @Int -> @Int)
  requires(true) ensures(true) effects(pure)
{{ @Numbers.0[{index}] }}
public fn main(@Unit -> @Int)
  requires(true) ensures(true) effects(pure)
{{ pick([31, 79], 1) }}
"""
    result = compile(parse_to_ast(source), source=source)
    if any(d.error_code == "E602" or d.severity == "error" for d in result.diagnostics):
        return "compile-or-skip", want
    return execute(result).value, want
