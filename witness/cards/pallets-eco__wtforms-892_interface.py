"""The requested wtforms.fields.simple.ButtonField renders a submit button
with visible label and string data. Compare parsed markup, not whitespace,
attribute order or optional attributes. Exercise the given defaults and post."""
CASES=[("Save","save",None),("Delete","delete",None),("Save","save","continue"),
       ("Label",None,"open"),("Edit","edit","0"),("Label",None,None)]
def probe(case):
    from wtforms import Form
    from wtforms.fields import simple
    from html.parser import HTMLParser
    label,default,post=case
    if not hasattr(simple,"ButtonField"):
        return "missing","ButtonField"
    kw={"render_kw":{"formaction":"/delete","value":"delete"}} if label=="Delete" else {"default":default}
    class F(Form):
        submit=simple.ButtonField(label,**kw)
    class Data(dict):
        def getlist(self,key):
            return [self[key]] if key in self else []
    field=F(Data(submit=post) if post is not None else None).submit
    parsed=[]
    class Parser(HTMLParser):
        def handle_starttag(self,tag,attrs):
            params=dict(attrs)
            parsed.extend([tag,params.get("type"),params.get("name")])
            if label=="Delete":
                parsed.extend([params.get("formaction"),params.get("value")])
        def handle_data(self,data):
            if data.strip():
                parsed.append(data.strip())
    Parser().feed(str(field()))
    expected=["button","submit","submit"]+(["/delete","delete"] if label=="Delete" else [])+[label]
    if post is not None or label=="Save":
        parsed.append(field.data)
        expected.append(post if post is not None else default)
    return parsed,expected
