"""Independent comparators. Ground truth comes from construction or the withheld report, not these engines."""
import json,jsonschema,jsonschema_rs
for fn in (lambda s,x:jsonschema.Draft7Validator(s).is_valid(x),lambda s,x:jsonschema_rs.Draft7Validator(s).is_valid(x)):
 out=''
 for s,x in json.load(open('inputs.json')):
  try:out+='1' if fn(s,x) else '0'
  except Exception:out+='?'
 print(out)
