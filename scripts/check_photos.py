"""Check every published cover, licence and optional deployed copy."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys
from urllib.request import urlopen

def check(item):
    mid, photo = item
    src = photo['src']
    assert Path(src).parent == Path("photos") and Path(src).stem.startswith(mid), src
    assert photo['source'].startswith('https://commons.wikimedia.org/wiki/File:'), src
    assert photo['terms'].startswith('https://creativecommons.org/'), src
    assert all(photo[k] for k in ('license','alt','author','width','height')), src
    data = Path(src).read_bytes()
    assert data.startswith(b'\xff\xd8') and data.endswith(b'\xff\xd9'), src
    if len(sys.argv)>1:
        with urlopen(sys.argv[1]+'/'+src,timeout=30) as response:
            assert response.read() == data, src
    return src

if __name__ == '__main__':
    rows = json.loads(Path('data/london.json').read_text())
    for row in rows:
        stops = row.get('stops', [])
        assert len({s['photo']['source'] for s in stops}) == len(stops), row['id']
        for stop in stops:
            assert stop['title'].strip() and stop['text'].strip(), row['id']
            if 'room' in stop:
                assert stop['guide'].startswith('https://') and stop['guideCheckedDate']
    photos = [(r["id"], item["photo"]) for r in rows for item in [r]+r.get("stops",r.get("architecture",[])) if item.get("photo")]
    with ThreadPoolExecutor(5) as pool:
        files = set(pool.map(check, photos))
    assert 'photos/design-museum.jpg' in files
    assert files == set(map(str,Path('photos').glob('*.jpg')))
    print(len(files),'images checked')
