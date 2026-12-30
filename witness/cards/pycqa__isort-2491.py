"""The opening-line comment on a wrapped aliased from-import must stay
on that line. isort/api.py exposes sort_code_string. Ignore formatting
other than comment attachment and retaining the imported alias."""
CASES=[("a_random_attribute","renamed_random_attribute","type: ignore[attr-defined]"),
       ("a_random_attribute","new_attribute","type: ignore"),
       ("another_attribute","renamed_variable","keep on module"),
       ("temporary_name","long_alias_for_this_name","type: ignore[attr-defined]")]
def probe(case):
    from isort.api import sort_code_string
    name,alias,comment=case
    module="a_long_name_to_enforce.splitting_across.two_lines"
    src=f"from {module} import (  # {comment}\n    {name} as {alias},\n)\n"
    result=sort_code_string(src)
    attached=[line.split("#",1)[1].strip() for line in result.splitlines()
              if line.startswith("from "+module+" import ") and "#" in line]
    return [attached,result.count(name+" as "+alias)],[[comment],1]
