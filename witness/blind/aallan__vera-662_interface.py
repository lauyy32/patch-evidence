"""Issue 662 extends bare array indexing to refined aliases. Exercise the
Bool element type and a computed Int index as in tests/test_codegen.py.
The compiled caller must retrieve the selected element without E602."""
CASES = [("Bool", "[false, true, false]", "1", 1),
         ("Int", "[7, 11, 23, 29]", "1 + 2", 29)]

def probe(case):
    from vera.parser import parse_to_ast
    from vera.codegen import compile, execute
    elem, values, index, value = case
    program = f"""
type Items = {{ @Array<{elem}> | array_length(@Array<{elem}>.0) > 0 }};
private fn pick(@Items -> @{elem})
  requires(true) ensures(true) effects(pure)
{{ @Items.0[{index}] }}
public fn main(@Unit -> @{elem})
  requires(true) ensures(true) effects(pure)
{{ pick({values}) }}
"""
    result = compile(parse_to_ast(program), source=program)
    if any(d.error_code == "E602" or d.severity == "error" for d in result.diagnostics):
        return "unsupported or error", value
    return int(execute(result).value), value
