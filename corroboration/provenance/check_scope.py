"""Regression cases for the three nested name filters."""
from test_scope import projection,sha


def masks(body, tests=('test_old','test_new'), path='tests/test_x.py',other=()):
    nodes=[path+'::'+n for n in tests]+list(other)
    instance=dict(PASS_TO_PASS=nodes,test_patch=(
        f'diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n@@ -1,1 +1,2 @@ '+body))
    sets,_=projection(instance)
    assert sets[0]<=sets[1]<=sets[2]
    return [tuple(i for i,t in enumerate(nodes) if sha(t)[:20] in s) for s in sets]


if __name__=='__main__':
    assert masks("\n+import pytest")==[(),(),(0,1)]
    assert masks("\n-from a import X\n+from a import X, Y")==[(),(),(0,1)]
    for h in ["\n+from a import *","\n-from a import X\n+from a import Y",
              "\n+@pytest.fixture\n+def shared():\n+    pass","\n+pytestmark = mark"]:
        assert not any(masks(h))
    assert masks("\n+class TestNew:\n+    def test_new(self):\n+        pass",
                 ('TestOld::test_new','TestNew::test_new'))[1]==(0,)
    assert masks("class TestNew:\n-        assert a\n+        assert b",
                 ('TestOld::test_new','TestNew::test_new'))[1]==(0,)
    assert masks("\n+@pytest.mark.parametrize('i', [0])\n def test_new(i):",
                 ('test_old','test_new[0]'))[1]==(0,)
    other=['tests/unit/test_x.py::test_old','tests/test_x.py::test_new']
    assert masks("\n+def f(): pass",(),'tests/unit/conftest.py',other)[1]==(1,)
    assert not any(masks("\n+def pytest_configure(): pass",(),'tests/unit/conftest.py',other))
    print("Scope regression checks passed")
