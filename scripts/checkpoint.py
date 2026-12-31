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

def review_lists(rows, queue, checks):
    """Separate editorial coverage from visit evidence and first-pass status."""
    if len(rows) != len(queue) or {r['id'] for r in rows} != set(queue):
        raise ValueError('Audit and catalogue IDs differ')
    tasks = {
        'missing_cover': [], 'cover_needs_review': [], 'short_detail': [],
        'long_detail': [], 'visit_sources_needed': [], 'visit_changes': [],
    }
    for row in rows:
        mid = row['id']
        photo = row.get('photo')
        if not photo:
            tasks['missing_cover'].append(mid)
        elif (photo.get('src') != f'photos/{mid}.jpg'
              or not Path(photo['src']).is_file()
              or not all(photo.get(k) for k in
                         ('source', 'license', 'terms', 'author', 'alt', 'width', 'height'))):
            tasks['cover_needs_review'].append(mid)
        words = len((row.get('detail') or '').split())
        if words < 250:
            tasks['short_detail'].append(mid)
        elif words > 350:
            tasks['long_detail'].append(mid)
        tags = set(checks.get(mid, []))
        if queue[mid] != 'compare_sources' or 'need_other_domain' in tags:
            tasks['visit_sources_needed'].append(mid)
        if tags & {'review_source_change', 'check_price_proposal'}:
            tasks['visit_changes'].append(mid)
    return tasks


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
    tasks = review_lists(json.loads(Path('data/london.json').read_text()), queue, checks)
    print(metrics)
    print({key: len(ids) for key, ids in tasks.items()})
    if 'GITHUB_STEP_SUMMARY' in os.environ:
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as output:
            print(f"## Müze takibi\n\n{len(queue)} kayıt kontrol edildi. "
                  f"İlk inceleme bekleyen müze sayısı {len(first_pass)}.\n", file=output)
            labels = {
                'missing_cover': 'Kapak fotoğrafı eksik',
                'cover_needs_review': 'Kapak dosyası veya künyesi kontrol edilmeli',
                'short_detail': 'Açıklama 250 kelimeden kısa',
                'long_detail': 'Açıklama 350 kelimeden uzun',
                'visit_sources_needed': 'Ana kaynak veya farklı alan adından ziyaret bilgisi eksik',
                'visit_changes': 'Kaynak değişikliği veya fiyat önerisi incelenecek',
            }
            print('| İnceleme konusu | Kayıt |\n|---|---:|', file=output)
            for key, ids in tasks.items():
                print(f'| {labels[key]} | {len(ids)} |', file=output)
            print('\nListeler örtüşebilir. Kaynak sayısı doğruluk garantisi vermez.\n', file=output)
            for tag, count in Counter(t for tags in checks.values() for t in tags).most_common():
                print(f"- {tag} ({count})", file=output)
    save(Path('museum-queue.json'), dict(date=audit['date'], counts=counts, first_pass=first_pass, queue=queue, checks=checks, tasks=tasks))
    if 'GITHUB_OUTPUT' in os.environ:
        with open(os.environ['GITHUB_OUTPUT'],'a') as output:
            print('metrics='+metrics,file=output)
