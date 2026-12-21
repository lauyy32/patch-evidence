import ast,unittest
from observe_client import guards,render
from inherited import mine
class ObserverTests(unittest.TestCase):
 def test_changed_names(self):
  client=ast.parse("def display(x):\n if x:\n  target = view.attr(x)\n  if target:\n   props = {'title': target}")
  rec=list(guards(client,'Omit "title= attribute'))
  self.assertEqual(len(rec),1)
  self.assertEqual(rec[0]['key'],'title')
  self.assertEqual(list(guards(client,'Remove "id= attribute')),[])
 def test_non_reaching(self):
  client=ast.parse("def display(x):\n if x:\n  target = view.attr(y)\n  if target:\n   props = {'title': target}")
  self.assertEqual(list(guards(client,'Omit "title= attribute')),[])
 def test_unknown_instance(self):
  self.assertIsNone(render(ast.parse("def act(self, s):\n if s and self.flag:s += 'x'\n return s").body[0],'a'))
 def test_unrelated_doc(self):
  tree=ast.parse("class C:\n def send(self,s):\n  'Return None if no input is available'\n  return s")
  self.assertFalse(mine(tree))
if __name__=='__main__':unittest.main()
