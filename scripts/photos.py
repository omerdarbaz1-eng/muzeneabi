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
choices=read(out/'choices.json')
picks={k:0 for k in 'all-hallows-by-the-tower-crypt-museum apsley-house art-in-perpetuity-trust black-cultural-archives brixton-windmill enfield-museum mansion-house moca-london musical-museum old-speech-room-gallery-and-museum-harrow-school spencer-house wesley-s-chapel-museum-of-methodism-and-john-wesley-s-house whitehall-historic-house v-a-east-storehouse'.split()}
picks.update({'sutton-house':1,'v-a-east-museum':4,'the-national-archives-kew':3,'fusiliers-museum':1})
titles={'cinema-museum':'Cinema Museum (London)','fan-museum':'Fan Museum, Greenwich','forty-hall-museum':'Forty Hall','freud-museum':'Freud Museum','garden-museum':'Garden Museum','golden-hinde':'Golden Hinde (1973)','horniman-museum-and-gardens':'Horniman Museum','hunterian-museum':'Hunterian Museum (London)','kelmscott-house-museum':'Kelmscott House','little-holland-house':'Little Holland House, Sutton','london-transport-museum-depot':'London Transport Museum Depot','magic-circle-museum':'The Magic Circle (organisation)','osterley-park-and-house':'Osterley Park','postal-museum':'The Postal Museum, London','pushkin-house':'Pushkin House, London','queen-charlotte-s-cottage':"Queen Charlotte's Cottage",'red-house':'Red House, Bexleyheath','strawberry-hill':'Strawberry Hill House','valentines-mansion':'Valentines Mansion','wimbledon-windmill-museum':'Wimbledon Windmill','the-charterhouse':'London Charterhouse','brunei-gallery':'Brunei Gallery, SOAS','royal-observatory-greenwich':'Royal Observatory, Greenwich','lambeth-palace':'Lambeth Palace','boston-manor-house':'Boston Manor House','royal-college-of-physicians-museum':'Royal College of Physicians','jewel-tower':'Jewel Tower','london-sewing-machine-museum':'London Sewing Machine Museum','dorich-house':'Dorich House Museum','the-showroom':'The Showroom (gallery)','serpentine-galleries':'Serpentine Gallery'}
with concurrent.futures.ThreadPoolExecutor(3) as pool:
    selected={k:choices[k][i] for k,i in picks.items()}
    for k,v in zip(titles,pool.map(discover,[dict(name=n) for n in titles.values()])):
        if v.lower().endswith(('.jpg','.jpeg')):selected[k]=v
    new={}
    for k,result in zip(selected,pool.map(collect,[('extra-'+k,n) for k,n in selected.items()])):
        if result:new[k]=result
(out/'additional.json').write_text(json.dumps(new,ensure_ascii=False,indent=2))
