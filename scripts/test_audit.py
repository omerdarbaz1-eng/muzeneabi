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
    def test_proposals(self):
        from propose_updates import propose
        audit={'records':[{'id':'x','name':'X','current_price':'10','official_source':'https://museum.example/visit','sources':[]}]}
        signal={'value':'adult price mention £14','hosts':['museum.example','tourism.example'],'multiple_hosts':True}
        review={'candidates':[{'id':'x','signals':[signal]}]}
        self.assertEqual(propose(audit,review),[])
        audit['records'][0]['sources'] = [
            dict(url='https://'+domain+'/visit', status='fetched', evidence=['Adult £14'])
            for domain in signal['hosts']]
        self.assertEqual(propose(audit,review)[0]['proposed_price'],'14')
        signal['multiple_hosts']=False
        self.assertEqual(propose(audit,review),[])
    def test_guarded_update(self):
        from apply_verified import apply
        from datetime import date
        r={'id':'x','price':'10','about':'keep'}
        u={'id':'x','field':'price','old':'10','new':'14','verified':True,'sources':['https://museum.example/visit','https://tourism.example/visit'],'checked_date':date.today().isoformat()}
        self.assertEqual(apply([r.copy()],[u])[0]['about'],'keep')
        self.assertEqual(apply([r.copy()],[u])[0]['price'],'14')
        with self.assertRaises(ValueError): apply([r.copy()],[dict(u,old='9')])
        with self.assertRaises(ValueError): apply([r.copy()],[dict(u,verified=False)])
        with self.assertRaises(ValueError): apply([r.copy()],[dict(u,sources=u['sources'][:1])])
if __name__=='__main__': unittest.main()
