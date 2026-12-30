"""The ButtonField interface separates the visible label from the submitted
string. Check the default value attribute and a render_kw override after
changing the bound Field label, without depending on widget class names."""
CASES = [("Store draft", None), ("Store and close", "finish")]

def probe(case):
    from wtforms import Form
    from wtforms.fields import simple
    from html.parser import HTMLParser
    text, override = case
    if not hasattr(simple, "ButtonField"):
        return "missing", "ButtonField"

    class F(Form):
        action = simple.ButtonField("Save", default="save",
            render_kw={"value": override} if override is not None else {})

    field = F().action
    field.label.text = text
    rendered = []
    class Parser(HTMLParser):
        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            rendered.extend([tag, attrs.get("type"), attrs.get("name"), attrs.get("value")])
        def handle_data(self, data):
            if data.strip():
                rendered.append(data.strip())

    Parser().feed(str(field()))
    return rendered, ["button", "submit", "action", override or "save", text]
