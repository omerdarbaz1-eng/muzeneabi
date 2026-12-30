"""Produce a stable per-ID review queue without publishing source claims."""
import json
import os
from collections import Counter
from pathlib import Path
from batch import save

def checkpoint(records):
    queue = {}
    for r in records:
        pages = r['sources']
        usable = [s for s in pages if s['status']=='fetched' and s.get('evidence')]
        if not usable:
            status = 'no_evidence'
        elif not any(s['url']==r['official_source'] for s in usable):
            status = 'missing_primary'
        elif len(usable)==1:
            status = 'primary_only'
        else:
            status = 'compare_sources'
        queue[r['id']] = status
    return queue

if __name__=='__main__':
    audit = json.loads(Path('museum-audit.json').read_text())
    queue = checkpoint(audit['records'])
    counts = Counter(queue.values())
    proposals = json.loads(Path('museum-proposals.json').read_text())
    metrics = '-'.join(f'{key}-{counts[key]}' for key in
                       ('no_evidence','missing_primary','primary_only','compare_sources'))
    metrics += f'-proposals-{len(proposals)}'
    print(metrics)
    save(Path('museum-queue.json'), dict(date=audit['date'], counts=counts, queue=queue))
    if 'GITHUB_OUTPUT' in os.environ:
        with open(os.environ['GITHUB_OUTPUT'],'a') as output:
            print('metrics='+metrics,file=output)
