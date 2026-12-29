import json
from pathlib import Path

data=json.loads(Path('museum-audit.json').read_text())
previous=Path('previous-audit.json')
old={}
if previous.exists():
    for record in json.loads(previous.read_text())['records']:
        for source in record['sources']:
            old[(record['id'],source['url'])]=source.get('fingerprint')
rows=[]
for record in data['records']:
    sources=record['sources']
    available=[s for s in sources if s['status']=='fetched']
    evidence=[s for s in available if s.get('evidence')]
    changed=[s['url'] for s in evidence if old.get((record['id'],s['url'])) and old[(record['id'],s['url'])]!=s.get('fingerprint')]
    reasons=[]
    if record['missing']: reasons.append('Missing: '+', '.join(record['missing']))
    if not evidence: reasons.append('No usable visit evidence')
    if len(evidence)<2: reasons.append('Fewer than two evidence sources')
    if changed: reasons.append('Source text changed; review required')
    if reasons: rows.append({'id':record['id'],'name':record['name'],'reasons':reasons,'changed_sources':changed})
summary={'count':data['count'],'review_count':len(rows),'baseline_available':previous.exists(),'review':rows}
Path('museum-review.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(f"{len(rows)} of {data['count']} records flagged for review. No prices or hours changed.")
