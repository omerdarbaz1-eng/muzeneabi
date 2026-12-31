import json, re
from urllib.parse import urlsplit
from pathlib import Path

data=json.loads(Path('museum-audit.json').read_text())
previous=Path('previous-audit.json')
old={}
if previous.exists():
    for record in json.loads(previous.read_text())['records']:
        for source in record['sources']:
            old[(record['id'],source['url'])]=source.get('fingerprint')
rows=[]
candidates=[]
for record in data['records']:
    sources=record['sources']
    available=[s for s in sources if s['status']=='fetched']
    evidence=[s for s in available if s.get('evidence')]
    signals={}
    for s in evidence:
        host=(urlsplit(s['url']).hostname or '').removeprefix('www.')
        for line in s['evidence']:
            if re.search(r'free (general )?(admission|entry)|admission is free|entry is free',line,re.I):
                signals.setdefault('free admission',set()).add(host)
            for price in re.findall(r'£\s*(\d+(?:\.\d{1,2})?)',line):
                if re.search(r'adult',line,re.I):
                    signals.setdefault('adult price mention £'+format(__import__('decimal').Decimal(price).normalize(),'f'),set()).add(host)
            if re.search(r'\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|daily|every day)\b',line,re.I):
                for start,end in re.findall(r'\b(\d{1,2}[:.]\d{2})\s*(?:–|—|-|to)\s*(\d{1,2}[:.]\d{2})\b',line,re.I):
                    signals.setdefault('hours mention '+start.replace('.',':')+'–'+end.replace('.',':'),set()).add(host)
    candidates.append({'id':record['id'],'name':record['name'],'signals':[{'value':k,'hosts':sorted(v),'multiple_hosts':len(v)>=2} for k,v in signals.items()]})
    closures=[{'url':s['url'],'line':line} for s in evidence for line in s['evidence'] if re.search(r'closed|closure|bank holiday|christmas|new year',line,re.I)]
    candidates[-1]['closure_mentions']=closures[:30]
    changed=[s['url'] for s in available if old.get((record['id'],s['url'])) and old[(record['id'],s['url'])]!=s.get('fingerprint')]
    reasons=[]
    if record['missing']: reasons.append('Missing: '+', '.join(record['missing']))
    if not evidence: reasons.append('No usable visit evidence')
    if len({(urlsplit(s['url']).hostname or '').removeprefix('www.') for s in evidence})<2: reasons.append('Fewer than two evidence sources')
    if not any(s['url']==record.get('official_source') for s in evidence): reasons.append('Primary source evidence missing')
    if len([k for k in signals if k.startswith('adult price') or k=='free admission'])>1: reasons.append('Conflicting or multiple price mentions')
    if closures: reasons.append('Review closure or holiday mention')
    if changed: reasons.append('Source text changed; review required')
    if reasons: rows.append({'id':record['id'],'name':record['name'],'reasons':reasons,'changed_sources':changed})
summary={'count':data['count'],'review_count':len(rows),'baseline_available':previous.exists(),'review':rows}
summary['candidates']=candidates
Path('museum-review.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(f"{len(rows)} of {data['count']} records flagged for review. No prices or hours changed.")
