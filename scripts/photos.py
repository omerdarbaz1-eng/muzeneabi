from pathlib import Path
import requests,json
from bs4 import BeautifulSoup
out=Path('photo-review')
out.mkdir(exist_ok=True)
headers={'User-Agent':'MuseumLondonPhotos/1.0 (https://github.com/omerdarbaz1-eng/muzeneabi)'}
def get(url,**kw):
    r=requests.get(url,headers=headers,timeout=15,**kw)
    r.raise_for_status()
    return r
import re,time,concurrent.futures,urllib.parse
overrides={'Natural History Museum':'Natural History Museum, London','National Portrait Gallery':'National Portrait Gallery, London','Science Museum':'Science Museum, London','National Gallery':'National Gallery','Victoria and Albert Museum':'Victoria and Albert Museum','Imperial War Museum London':'Imperial War Museum London','Design Museum':'Design Museum','London Museum':'London Museum (2024)','The Wallace Collection':'Wallace Collection','Freud Museum':'Freud Museum London','Royal Academy of Arts':'Royal Academy of Arts','Leighton House Museum':'Leighton House Museum','Museum of the Home':'Museum of the Home'}
def discover(row):
    time.sleep(.65)
    try:
        name=overrides.get(row['name'],row['name'])
        url='https://en.wikipedia.org/wiki/'+urllib.parse.quote(name.replace(' ','_'))
        soup=BeautifulSoup(get(url).content,'html.parser')
        for img in soup.select('table.infobox img, section[data-mw-section-id="0"] figure img'):
            src=img.get('src','')
            if '/commons/thumb/' not in src:continue
            name=urllib.parse.unquote(src.split('/')[-2])
            if not re.search(r'\.jpe?g$',name,re.I):continue
            if re.search(r'logo|portrait of|roundel',name,re.I):continue
            return name
    except Exception as e:return str(e)[:45]
    return ''
def collect(item):
    mid,name=item
    if not name.lower().endswith(('.jpg','.jpeg')):return
    path=out/(mid+'.jpg')
    if path.exists():return
    time.sleep(.8)
    try:
        query=dict(action='query',titles='File:'+name,prop='imageinfo',iiprop='extmetadata|url',iiurlwidth=960,format='json',redirects=1)
        page=next(iter(get('https://commons.wikimedia.org/w/api.php',params=query).json()['query']['pages'].values()))
        info=page['imageinfo'][0]
        meta=info['extmetadata']
        def field(k):
            return BeautifulSoup(meta.get(k,{}).get('value',''),'html.parser').get_text(' ',strip=True)
        license=field('LicenseShortName')
        author=field('Artist')
        if not re.fullmatch('CC (BY|BY-SA) [1234]\.[05]( uk)?|CC0|Public domain',license) or not author or len(author)>140:raise ValueError(license+' '+author[:80])
        url=info.get('thumburl',info['url'])
        if urllib.parse.urlsplit(url).hostname not in ['upload.wikimedia.org','thumb.wikimedia.org']:raise ValueError(url)
        data=get(url).content
        if not data.startswith(b'\xff\xd8') or len(data)>1500000:raise ValueError('format/size')
        path.write_bytes(data)
        return dict(author=author,license=license,terms=field("LicenseUrl") or ("https://creativecommons.org/publicdomain/mark/1.0/" if license=="Public domain" else ""),source=info['descriptionurl'],description=field('ImageDescription')[:220],attribution=field('Attribution')[:200])
    except Exception as e:return str(e)[:180]
queries=dict(enumerate('''Great Court British Museum roof
British Museum reading room exterior
British Museum Sutton Hoo helmet
British Museum Lewis chessmen
British Museum Easter Island Hoa
Tower Bridge engine rooms
Tower Bridge glass floor
Tower Bridge bascules open
Kew Gardens Temperate House
Kew Gardens Palm House interior
Kew Gardens Treetop Walkway
Kew Gardens Great Pagoda
Kew Gardens Waterlily House
Tulip Stairs Greenwich
Great Hall Queens House Greenwich
Queens House Greenwich colonnade
Greenwich Observatory Time Ball
Greenwich Observatory Meridian line
Greenwich Observatory Great Equatorial Telescope
Cutty Sark figurehead
Cutty Sark copper hull
Cutty Sark wheel
Hampton Court Great Hall
Hampton Court astronomical clock
Hampton Court maze
Hampton Court kitchens
Tower London Traitors Gate
White Tower London Chapel
Tower London ravens
HMS Belfast guns
HMS Belfast bridge
HMS Belfast engine room
Churchill War Rooms cabinet room
Churchill War Rooms map room
Churchill War Rooms bedroom
Eltham Palace entrance hall
Eltham Palace great hall
Eltham Palace moat
Somerset House courtyard fountains
Somerset House Nelson staircase
Somerset House river terrace
National Gallery London Arnolfini Portrait
Ambassadors Holbein National Gallery
Fighting Temeraire Turner
Natural History Museum London ceiling
Natural History Museum London Darwin statue
Natural History Museum London escalator
Victoria Albert Museum courtyard
Victoria Albert Museum cast courts
Victoria Albert Museum Morris Room
Barbican Conservatory London
Barbican Centre lakeside
Barbican London highwalk
Royal Albert Hall London frieze
Tate Modern switch house
Tate Modern tanks
Tate Modern bridge turbine
National Maritime Museum Nelson ship bottle
National Maritime Museum Great Map
National Maritime Museum Greenwich barge'''.splitlines()))
def find(item):
    mid,q=item
    time.sleep(.8)
    try:
        query=dict(action='query',list='search',srsearch=' '.join('intitle:'+s for s in q.split()),srnamespace=6,srlimit=10,format='json')
        hits=get('https://commons.wikimedia.org/w/api.php',params=query).json()['query']['search']
        candidates=[h['title'][5:] for h in hits if h['title'].lower().endswith(('.jpg','.jpeg'))]
        for name in candidates[:3]:
            result=collect(('stop-'+str(mid),name))
            if isinstance(result,dict):return result
    except Exception:return None
with concurrent.futures.ThreadPoolExecutor(3) as pool:
    rows={k:v for k,v in zip(queries,pool.map(find,queries.items())) if v}
(out/'stops.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
