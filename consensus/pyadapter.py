import json, datetime, sys
import mistune, regex, tomli, uri_template, isoweek, semver, semantic_version
def valid(s):
 try:tomli.loads(s);return True
 except tomli.TOMLDecodeError:return False
def cmp(x):
 a,b=map(semantic_version.Version,x)
 return int(a>b)-int(a<b)
actions={'mistune':mistune.create_markdown(escape=False),'regex':lambda s:regex.findall(r'\X',s),
 'tomli':valid,'uri-template':lambda q:uri_template.URITemplate(q[0]).expand(**q[1]),
 'isoweek':lambda s:list(isoweek.Week.withdate(datetime.date.fromisoformat(s))),
 'semver':lambda q:semver.compare(*q),'semantic-version':cmp}
data=json.load(open('data'));out={}
for d,ns in data['names'].items():
 for n in ns:
  values=[];err=0
  for x in data['inputs'][d]:
   try:values.append(actions[n](x))
   except Exception as e:
    if err<3:print(n,type(e).__name__,str(e)[:80],file=sys.stderr)
    err+=1;values.append(None)
  out[n]=values
print(json.dumps(out))
