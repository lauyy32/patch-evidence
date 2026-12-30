"""The ButtonField interface separates posted strings, visible labels and
render_kw. WTForms Field.__call__ accepts extra HTML attributes. Exercise
an empty submitted value and an explicit render override on a prefixed form."""
CASES = [("", "archive"), ("007", "retry")]


def probe(case):
    from html.parser import HTMLParser
    from wtforms import Form
    from wtforms.fields import simple

    posted, value = case
    if not hasattr(simple, "ButtonField"):
        return "missing", "ButtonField"

    class F(Form):
        action = simple.ButtonField("Save changes", default="save",
                                    render_kw={"value": "archive", "formaction": "/edit"})

    class Data(dict):
        def getlist(self, key):
            return [self[key]] if key in self else []

    field = F(Data({"row-action": posted}), prefix="row-").action
    observed = []

    class Parser(HTMLParser):
        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            observed.extend([tag, a.get("type"), a.get("name"), a.get("value"), a.get("formaction")])

        def handle_data(self, text):
            if text.strip():
                observed.append(text.strip())

    Parser().feed(str(field(value=value) if posted else field()))
    return [field.data, *observed], [posted, "button", "submit", "row-action", value, "/edit", "Save changes"]
