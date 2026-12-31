import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from decimal import Decimal

def host(url):
    return (urlsplit(url or '').hostname or '').removeprefix('www.')

def general_rate(line, price):
    """Conservative match. Ambiguous lines remain in the wider review."""
    line = ' '.join(line.lower().split()).rstrip('.')
    if price == '0':
        return bool(re.fullmatch(
            r'(?:free general (?:entry|admission)|(?:general )?(?:admission|entry) is free'
            r'|free (?:entry|admission) (?:for (?:all|everyone)|to (?:the )?museum))', line))
    match = re.fullmatch(
        r'(?:standard )?adults?(?: (?:admission|entry|ticket))?\s*[:–-]?\s*£\s*(\d+(?:\.\d{1,2})?)', line)
    return bool(match and Decimal(match[1]) == Decimal(price))


def supporting_pages(record, price):
    primary = record.get('official_source')
    pages = []
    for page in record['sources']:
        url = page['url']
        if page.get('status') != 'fetched' or not host(url):
            continue
        lines = [line for line in page.get('evidence', []) if general_rate(line, price)]
        if lines:
            pages.append(dict(url=url, lines=lines))
    if not any(p['url'] == primary for p in pages):
        return []
    if not any(host(p['url']) != host(primary) for p in pages):
        return []
    return pages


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
        pages = supporting_pages(r, price)
        if not pages: continue
        current=str(r.get('current_price') or '')
        try:
            if Decimal(current)==Decimal(price): continue
        except Exception: pass
        out.append({'id':r['id'],'name':r['name'],'current_price':current,'proposed_price':price,'hosts':sorted({host(p['url']) for p in pages}),
                    'evidence':pages,'status':'review_required'})
    return out

if __name__=='__main__':
    audit=json.loads(Path('museum-audit.json').read_text())
    review=json.loads(Path('museum-review.json').read_text())
    proposals=propose(audit,review)
    Path('museum-proposals.json').write_text(json.dumps(proposals,ensure_ascii=False,indent=2))
    print(f'{len(proposals)} price proposals require review; catalogue unchanged.')
