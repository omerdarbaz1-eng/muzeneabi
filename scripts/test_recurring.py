import json
import os
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import batch


class RecurringAudit(unittest.TestCase):
    def test_monitor_after_first_pass(self):
        scripts = Path(__file__).resolve().parent
        urls = ['https://museum.example', 'https://guide.example']
        rows = [dict(id=str(i), name='Example', source=urls[0], other=urls[1],
                     price='9') for i in range(296)]
        page = dict(status='fetched', evidence=['Adult £10', 'Closed for Christmas'],
                    fingerprint='new')
        with tempfile.TemporaryDirectory() as tmp, patch.object(batch, 'inspect', return_value=page) as fetch, patch('batch.time.sleep'):
            original = Path.cwd()
            try:
                os.chdir(tmp)
                Path('data').mkdir()
                Path('research').mkdir()
                batch.save(Path('data/london.json'), rows)
                batch.save(Path('research/partial.json'), ['0'])
                batch.save(Path('previous-audit.json'), dict(records=[
                    dict(id='0', sources=[dict(url=urls[0], fingerprint='old')])]))
                batch.run()
                batch.run()
                self.assertEqual(fetch.call_count, 2)
                for path in Path('results').glob('*.json'):
                    batch.save(path, dict(json.loads(path.read_text()), timestamp=0))
                batch.run()
                self.assertEqual(fetch.call_count, 4)
                with patch.dict(os.environ, GITHUB_OUTPUT='out', GITHUB_STEP_SUMMARY='summary'):
                    for script in ('summarize_audit','propose_updates','checkpoint'):
                        runpy.run_path(str(scripts / (script+'.py')), run_name='__main__')
                report = json.loads(Path('museum-queue.json').read_text())
                self.assertEqual(len(report['queue']), 296)
                self.assertEqual(report['first_pass'], [str(i) for i in range(1,296)])
                for tag in ('review_source_change','review_closure','check_price_proposal'):
                    self.assertIn(tag, report['checks']['0'])
                self.assertEqual(json.loads(Path('data/london.json').read_text()), rows)
            finally:
                os.chdir(original)
