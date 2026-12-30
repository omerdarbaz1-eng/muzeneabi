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
rows=json.load(open('data/london.json'))
rows.sort(key=lambda r:r['id']!='design-museum')
def read(f):
    return json.loads(f.read_text()) if f.exists() else {}
names=read(out/'names.json')
meta=read(out/'meta.json')
with concurrent.futures.ThreadPoolExecutor(3) as pool:
    todo=[r for r in rows if r['id'] not in names]
    for row,name in zip(todo,pool.map(discover,todo)):names[row['id']]=name
    todo=[item for item in names.items() if not isinstance(meta.get(item[0]),dict)]
    for (mid,name),result in zip(todo,pool.map(collect,todo)):
        if result:meta[mid]=result
for filename,d in [('names',names),('meta',meta)]:
    (out/(filename+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2))
def search(row):
    mid=row['id']
    time.sleep(1)
    aliases={'london-transport-museum-depot':'Acton depot','design-museum':'Design Museum Kensington','queen-s-house':"Queen's House Greenwich",'postal-museum':'Postal Museum London','science-gallery-london':'Science Gallery London','v-a-east-storehouse':'V&A East Storehouse','v-a-east-museum':'V&A East Museum','freud-museum':'Freud Museum London','brunei-gallery':'Brunei Gallery SOAS','all-hallows-by-the-tower-crypt-museum':'All Hallows by the Tower','queen-s-diamond-jubilee-galleries':'Westminster Abbey triforium','london-museum':'London Museum Smithfield'}
    q=aliases.get(mid,row['name'])
    try:
        query=dict(action='query',list='search',srsearch=q+' London filetype:bitmap',srnamespace=6,srlimit=6,format='json')
        hits=get('https://commons.wikimedia.org/w/api.php',params=query).json()['query']['search']
        return [h['title'][5:] for h in hits if h['title'].lower().endswith(('.jpg','.jpeg'))]
    except Exception as e:return []
missing=read(Path('scripts/missing-photos.json'))
todo=[r for r in rows if r['id'] in missing and not isinstance(meta.get(r['id']),dict)]
choices=read(out/'choices.json')
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    for row,result in zip(todo,pool.map(search,todo)):
        choices[row['id']]=result
(out/'choices.json').write_text(json.dumps(choices,ensure_ascii=False,indent=2))
