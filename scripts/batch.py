"""Recurring catalogue audit. One worker per host, one checkpoint per URL."""
import json
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from urllib.parse import urlsplit
from audit_museums import inspect, sources

def save(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
    tmp.replace(path)

def pending(data, partial):
    ids = {r['id'] for r in data}
    if len(ids)!=len(data) or len(ids)<296 or not all(ids):
        raise ValueError('Invalid catalogue')
    if len(set(partial))!=len(partial) or not set(partial)<=ids:
        raise ValueError('Invalid checkpoint')
    return [r for r in data if r['id'] not in partial]

def run():
    rows = json.loads(Path('data/london.json').read_text())
    remaining = pending(rows, json.loads(Path('research/partial.json').read_text()))
    first_pass = [row['id'] for row in remaining]
    cache = Path('results')
    cache.mkdir(exist_ok=True)
    groups = {}
    for row in rows:
        for url in sources(row):
            groups.setdefault(urlsplit(url).hostname, {})[url] = None

    def scan(group):
        from hashlib import sha256
        for url in group:
            path = cache / (sha256(url.encode()).hexdigest()+'.json')
            if path.exists():
                item = json.loads(path.read_text())
                ttl = 1
                if 0 <= time.time()-item['timestamp'] < ttl*86400:
                    yield url, item
                    continue
            item = dict(inspect(url), timestamp=time.time(), url=url)
            save(path, item)
            yield url, item
            time.sleep(1)

    with ThreadPoolExecutor(max_workers=12) as pool:
        jobs = [pool.submit(lambda g: dict(scan(g)), group)
                for group in sorted(groups.values(), key=len, reverse=True)]
        results = {}
        for job in as_completed(jobs):
            results.update(job.result())
    report = []
    for r in rows:
        report.append(dict(id=r['id'], name=r['name'], official_source=r.get('source'),
            current_price=r.get('price'), current_hours=r.get('hours'),
            missing=[k for k in ('price','hours','addr','building','detail','pass') if not r.get(k)],
            sources=[results[url] for url in sources(r)]))
    save(Path('museum-audit.json'),dict(date=datetime.now(timezone.utc).isoformat(),
                                       count=len(rows),first_pass=first_pass,records=report))
    print(len(rows),'museums,',len(results),'URLs')

if __name__=='__main__':
    run()
