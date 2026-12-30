"""Issue 662 requires indexing a nonempty refined array without skipped functions or E602. Use vera.parser and vera.codegen as in tests/test_codegen.py, with the main shape from ch02_type_alias_array. Only valid integer indices."""
CASES = [([1, 2, 3], 0), ([17], 0), ([8, 6], 1), ([0, 10, 25], 2)]

def probe(case):
    from vera.parser import parse_to_ast
    from vera.codegen import compile, execute
    values, index = case
    source = f"""
type NonEmptyArray = {{ @Array<Int> | array_length(@Array<Int>.0) > 0 }};
private fn head(@NonEmptyArray -> @Int)
  requires(true) ensures(true) effects(pure)
{{ @NonEmptyArray.0[{index}] }}
public fn main(@Unit -> @Int)
  requires(true) ensures(true) effects(pure)
{{ head({values}) }}
"""
    result = compile(parse_to_ast(source), source=source)
    if any(d.error_code == "E602" or d.severity == "error" for d in result.diagnostics):
        return ["skipped-or-error", None], ["executed", values[index]]
    return ["executed", execute(result).value], ["executed", values[index]]
