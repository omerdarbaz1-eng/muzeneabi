import json
from pathlib import Path
from urllib.parse import urlsplit
from decimal import Decimal

def host(url):
    return (urlsplit(url or '').hostname or '').removeprefix('www.')

def propose(audit, review):
    records={r['id']:r for r in audit['records']}
    out=[]
    for candidate in review['candidates']:
        r=records[candidate['id']]
        signals=[s for s in candidate['signals'] if s['value']=='free admission' or s['value'].startswith('adult price mention £')]
        if len(signals)!=1: continue
        s=signals[0]
        if not s['multiple_hosts'] or host(r.get('official_source')) not in s['hosts']: continue
        price='0' if s['value']=='free admission' else s['value'].split('£')[-1]
        current=str(r.get('current_price') or '')
        try:
            if Decimal(current)==Decimal(price): continue
        except Exception: pass
        out.append({'id':r['id'],'name':r['name'],'current_price':current,'proposed_price':price,'hosts':s['hosts'],'evidence':[{'url':x['url'],'lines':x.get('evidence',[])} for x in r['sources'] if host(x['url']) in s['hosts']],'status':'review_required'})
    return out

if __name__=='__main__':
    audit=json.loads(Path('museum-audit.json').read_text())
    review=json.loads(Path('museum-review.json').read_text())
    proposals=propose(audit,review)
    Path('museum-proposals.json').write_text(json.dumps(proposals,ensure_ascii=False,indent=2))
    print(f'{len(proposals)} price proposals require review; catalogue unchanged.')
