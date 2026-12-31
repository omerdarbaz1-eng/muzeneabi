"""Produce a stable per-ID review queue without publishing source claims."""
import json
import os
from propose_updates import host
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

def comparisons(audit, review, proposals):
    """Screen supporting pages without treating domain counts as verification."""
    candidates = {c['id']: c for c in review['candidates']}
    flagged = {p['id'] for p in proposals}
    reasons = {r['id']: r['reasons'] for r in review['review']}
    result = {}
    for row in audit['records']:
        mid = row['id']
        primary = host(row['official_source'])
        domains = {host(s['url']) for s in row['sources']
                   if s['status']=='fetched' and s.get('evidence')}
        tags = []
        if candidates[mid].get('closure_mentions'):
            tags.append('review_closure')
        if 'Source text changed; review required' in reasons.get(mid, []):
            tags.append('review_source_change')
        if any(s['status'] != 'fetched' for s in row['sources']):
            tags.append('source_unavailable')
        if not any(s['url']==row['official_source'] and s['status']=='fetched'
                   and s.get('evidence') for s in row['sources']):
            result[mid] = tags + ['need_primary_evidence']
            continue
        signals = candidates[mid]['signals']
        shared = [s['value'] for s in signals
                  if primary in s['hosts'] and s['multiple_hosts']]
        if mid in flagged:
            tags.append('check_price_proposal')
        if 'Conflicting or multiple price mentions' in reasons.get(mid, []):
            tags.append('review_price_context')
        if len(domains)<2:
            tags.append('need_other_domain')
        elif not shared:
            tags.append('no_matching_signal')
        if 'free admission' in shared and row['current_price']=='0':
            tags.append('review_free_entry_match')
        if any(v.startswith('hours mention ') for v in shared):
            tags.append('review_hours_overlap')
        if any(v.startswith('adult price mention ') for v in shared):
            tags.append('review_adult_price_overlap')
        result[mid] = tags or ['review_manually']
    return result

if __name__=='__main__':
    audit = json.loads(Path('museum-audit.json').read_text())
    queue = checkpoint(audit['records'])
    counts = Counter(queue.values())
    proposals = json.loads(Path('museum-proposals.json').read_text())
    review = json.loads(Path("museum-review.json").read_text())
    checks = comparisons(audit, review, proposals)
    metrics = '-'.join(f'{key}-{counts[key]}' for key in
                       ('no_evidence','missing_primary','primary_only','compare_sources'))
    metrics += f'-proposals-{len(proposals)}'
    first_pass = audit['first_pass']
    print(metrics)
    if 'GITHUB_STEP_SUMMARY' in os.environ:
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as output:
            print(f"## Müze takibi\n\n{len(queue)} kayıt kontrol edildi. "
                  f"İlk inceleme bekleyen müze sayısı {len(first_pass)}.\n", file=output)
            for tag, count in Counter(t for tags in checks.values() for t in tags).most_common():
                print(f"- {tag} ({count})", file=output)
    save(Path('museum-queue.json'), dict(date=audit['date'], counts=counts, first_pass=first_pass, queue=queue, checks=checks))
    if 'GITHUB_OUTPUT' in os.environ:
        with open(os.environ['GITHUB_OUTPUT'],'a') as output:
            print('metrics='+metrics,file=output)
