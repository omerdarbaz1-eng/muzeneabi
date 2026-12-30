import unittest
import time
from datetime import date
from batch import pending
from checkpoint import checkpoint
from apply_verified import apply, validate_evidence

class BatchTests(unittest.TestCase):
    def test_skip(self):
        data = [dict(id=str(i)) for i in range(296)]
        self.assertEqual(pending(data,['0']),data[1:])
        for bad in (['unknown'],['1','1']):
            with self.assertRaises(ValueError):
                pending(data,bad)
        with self.assertRaises(ValueError):
            pending(data+[data[0]],[])

    def test_evidence(self):
        urls = ['https://a.example','https://b.example']
        rows = [dict(id='m',source=urls[0],price='9')]
        pages = [dict(url=url,status='fetched',timestamp=time.time(),evidence=['Adult £10']) for url in urls]
        audit = dict(records=[dict(id='m',official_source=urls[0],sources=pages)])
        u = dict(id='m',field='price',old='9',new='10',verified=True,sources=urls,
                 official_and_independent_confirmed=True,quotes=dict.fromkeys(urls,'Adult £10'),
                 checked_date=date.today().isoformat())
        validate_evidence(rows,[u],audit)
        self.assertEqual(apply(rows,[u])[0]['price'],'10')
        self.assertEqual(rows[0]['price'],'9')
        self.assertEqual(checkpoint(audit['records'])['m'],'compare_sources')
        for change in [dict(timestamp=0),dict(status='unavailable'),dict(evidence=['Other'])]:
            original = pages[0]
            pages[0] = dict(original,**change)
            with self.assertRaises(ValueError):
                validate_evidence(rows,[u],audit)
            pages[0] = original
        with self.assertRaises(ValueError):
            validate_evidence(rows,[dict(u,sources=urls[1:])],audit)
