"""Apply reviewed visit updates only; dry run by default."""
import argparse, json, time, fcntl
from pathlib import Path
from urllib.parse import urlsplit
from datetime import date, datetime, timezone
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

def validate_evidence(records, updates, audit):
    catalogue = {r['id']: r for r in records}
    reports = {r['id']: r for r in audit['records']}
    if len(reports) != len(audit['records']):
        raise ValueError('Ambiguous evidence')
    for u in updates:
        row = catalogue[u['id']]
        report = reports[u['id']]
        primary = row.get('source')
        if not primary or primary != report['official_source'] or primary not in u['sources']:
            raise ValueError('Primary source required')
        if u.get('official_and_independent_confirmed') is not True:
            raise ValueError('Confirm ownership and independence manually')
        pages = {page['url']: page for page in report['sources']}
        for url in u['sources']:
            page = pages[url]
            parsed = urlsplit(url)
            if parsed.scheme != 'https' or not parsed.hostname or parsed.username is not None:
                raise ValueError('Invalid source')
            age = time.time() - page['timestamp']
            fetched = datetime.fromtimestamp(page['timestamp'], timezone.utc).date()
            if not 0 <= age <= 7*86400 or fetched > date.fromisoformat(u['checked_date']):
                raise ValueError('Stale evidence')
            quote = u['quotes'][url]
            if page['status'] != 'fetched' or not quote.strip() or quote not in page['evidence']:
                raise ValueError('Evidence mismatch')
        if any(c in u['new'] for c in '<>'):
            raise ValueError('Plain text only')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('updates',type=Path)
    p.add_argument('--write',action='store_true')
    p.add_argument('--audit',type=Path,default=Path('museum-audit.json'))
    a=p.parse_args()
    path=Path('data/london.json')
    lock = Path(__file__).open()
    fcntl.flock(lock, fcntl.LOCK_EX)
    original = path.read_bytes()
    records=json.loads(original)
    if len(records)<296:
        raise ValueError('Incomplete catalogue')
    updates=json.loads(a.updates.read_text())
    validate_evidence(records, updates, json.loads(a.audit.read_text()))
    records=apply(records,updates)
    if a.write:
        if path.read_bytes()!=original:
            raise ValueError('Concurrent edit')
        tmp=path.with_suffix('.tmp')
        tmp.write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
        tmp.replace(path)
    print(f'{len(updates)} reviewed updates validated; write={a.write}')
if __name__=='__main__': main()
