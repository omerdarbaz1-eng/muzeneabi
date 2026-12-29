import json, tempfile, unittest, subprocess, sys
from pathlib import Path

SCRIPT=Path(__file__).resolve().with_name('summarize_audit.py')
class ReviewTests(unittest.TestCase):
    def test_conflict_and_independent_hosts(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            sources=[{'url':'https://museum.example/visit','status':'fetched','evidence':['Adult £14','Monday 10:00–17:00']},{'url':'https://tourism.example/visit','status':'fetched','evidence':['Adult £9','Monday 10:00–17:00']}]
            record={'id':'test','name':'Test','sources':sources,'missing':[],'official_source':sources[0]['url']}
            (p/'museum-audit.json').write_text(json.dumps({'count':1,'records':[record]}))
            subprocess.run([sys.executable,str(SCRIPT)],cwd=tmp,check=True)
            result=json.loads((p/'museum-review.json').read_text())
            self.assertIn('Conflicting or multiple price mentions',result['review'][0]['reasons'])
            self.assertTrue(any(s['multiple_hosts'] and s['value'].startswith('hours') for s in result['candidates'][0]['signals']))
            self.assertFalse((p/'data/london.json').exists())
if __name__=='__main__': unittest.main()
