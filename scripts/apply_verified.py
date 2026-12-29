"""Apply reviewed visit updates only; dry run by default."""
import argparse, json
from pathlib import Path
from urllib.parse import urlsplit
from datetime import date
from copy import deepcopy

def apply(records, updates):
    records=deepcopy(records)
    by_id={r['id']:r for r in records}
    if len(by_id)!=len(records): raise ValueError('Duplicate catalogue IDs')
    seen=set()
    for u in updates:
        key=(u['id'],u['field'])
        if key in seen: raise ValueError('Duplicate update')
        seen.add(key)
        if u['field'] not in ('price','hours'): raise ValueError('Unsupported field')
        if u.get('verified') is not True: raise ValueError('Review required')
        sources=u['sources']
        hosts={(urlsplit(s).hostname or '').removeprefix('www.') for s in sources if urlsplit(s).scheme=='https'}
        if len(hosts-{''})<2: raise ValueError('Two source hosts required')
        checked=date.fromisoformat(u['checked_date'])
        if checked>date.today() or (date.today()-checked).days>30: raise ValueError('Stale review')
        r=by_id[u['id']]
        if r.get(u['field'])!=u['old']: raise ValueError('Catalogue changed since review')
        if not isinstance(u['new'],str) or not u['new'].strip(): raise ValueError('Empty value')
        r[u['field']]=u['new']
        r['researchSources']=list(dict.fromkeys((r.get('researchSources') or [])+sources))
        r[u['field']+'CheckedDate']=u['checked_date']
    return records

def main():
    p=argparse.ArgumentParser()
    p.add_argument('updates',type=Path)
    p.add_argument('--write',action='store_true')
    a=p.parse_args()
    path=Path('data/london.json')
    records=json.loads(path.read_text())
    updates=json.loads(a.updates.read_text())
    records=apply(records,updates)
    if a.write:
        tmp=path.with_suffix('.tmp')
        tmp.write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
        tmp.replace(path)
    print(f'{len(updates)} reviewed updates validated; write={a.write}')
if __name__=='__main__': main()
