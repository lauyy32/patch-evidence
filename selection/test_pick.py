"""Regression tests for reading candidate files and peer-only evidence."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from pick import pick

class PickTest(unittest.TestCase):
    def test_candidate_eligibility(self):
        with TemporaryDirectory() as tmp:
            patches=[]
            for i,name in enumerate(('alpha','alpha','delta','delta','')):
                p=Path(tmp)/(str(i)+'.diff')
                diff=f'diff --git a/x.py b/x.py\n--- a/x.py\n+++ b/x.py\n@@ -1 +1 @@\n-old\n+{name}\n'
                p.write_text(diff if name else '',encoding='utf8')
                patches.append(str(p))
            a,b,c,d,blank=patches
            result=pick([a,b,c,blank],mode='mix')
            self.assertEqual(result['tied'],[a,b])
            self.assertEqual(result['selected'],result['ranking'][0]['file'])
            self.assertEqual(result['skipped'],[blank])
            self.assertEqual(pick([a,b,c],[d])['selected'],c)
            with self.assertRaises(ValueError):
                pick([blank],[d])
            with self.assertRaises(ValueError):
                pick([a,b],[],mode='panel')

if __name__=='__main__':
    unittest.main()
