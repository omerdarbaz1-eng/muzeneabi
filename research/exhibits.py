import re,json,concurrent.futures,time
from bs4 import BeautifulSoup
from audit_museums import fetch,AGENT
from urllib.robotparser import RobotFileParser
from urllib.parse import urlsplit
from urllib.error import HTTPError
urls={
2:'www.britishmuseum.org/collection/object/H_1939-1010-93',
3:'www.britishmuseum.org/collection/object/H_1831-1101-78',
4:'www.britishmuseum.org/collection/object/E_Oc1869-1005-1',
41:'www.nationalgallery.org.uk/paintings/jan-van-eyck-the-arnolfini-portrait',
42:'www.nationalgallery.org.uk/paintings/hans-holbein-the-younger-the-ambassadors',
43:'www.nationalgallery.org.uk/paintings/joseph-mallord-william-turner-the-fighting-temeraire',
0:'www.britishmuseum.org/about-us/british-museum-story/architecture/great-court',
1:'www.britishmuseum.org/about-us/british-museum-story/architecture/reading-room',
5:'www.towerbridge.org.uk/whats-on/engine-rooms',
6:'www.towerbridge.org.uk/whats-on/glass-floors',
7:'www.towerbridge.org.uk/lift-times',
13:'www.rmg.co.uk/queens-house/attractions/tulip-stairs',
14:'www.rmg.co.uk/queens-house/attractions/great-hall',
16:'www.rmg.co.uk/royal-observatory/attractions/time-ball',
17:'www.rmg.co.uk/royal-observatory/attractions/prime-meridian',
18:'www.rmg.co.uk/royal-observatory/attractions/great-equatorial-telescope',
22:'www.hrp.org.uk/hampton-court-palace/whats-on/great-hall/',
24:'www.hrp.org.uk/hampton-court-palace/whats-on/the-maze/',
25:'www.hrp.org.uk/hampton-court-palace/whats-on/henry-viiis-kitchens/',
28:'www.hrp.org.uk/tower-of-london/whats-on/the-ravens/',
48:'www.vam.ac.uk/articles/the-cast-courts',
50:'www.barbican.org.uk/whats-on/series/conservatory',
32:'www.iwm.org.uk/visits/churchill-war-rooms',
29:'www.iwm.org.uk/visits/hms-belfast',
35:'www.english-heritage.org.uk/visit/places/eltham-palace-and-gardens/',
57:'www.rmg.co.uk/national-maritime-museum/attractions/nelsons-ship-bottle'}
for i,k in enumerate(['temperate-house','palm-house','treetop-walkway','great-pagoda','waterlily-house'],8):urls[i]='www.kew.org/kew-gardens/whats-in-the-gardens/'+k
def check(host):
    robots=RobotFileParser()
    try:
        robots.parse(fetch('https://'+host+'/robots.txt').splitlines())
    except HTTPError as e:
        if e.code!=404:return {}
        robots.parse(['User-agent: *','Disallow:'])
    except Exception:return {}
    out={}
    for n,v in urls.items():
        if not v.startswith(host+'/'):continue
        url='https://'+v
        if not robots.can_fetch(AGENT,url):continue
        try:
            time.sleep(1)
            soup=BeautifulSoup(fetch(url),'html.parser')
            text=' '.join(soup.stripped_strings)
            out[n]=[url,soup.title.get_text(strip=True)[:90],re.findall(r'(?i)(?:not on display|on display|room [0-9]{1,3}|closed for|closed until|on loan|not currently)[^|]{0,42}',text)[:6]]
        except Exception:pass
    return out
with concurrent.futures.ThreadPoolExecutor(6) as pool:
    data={k:v for d in pool.map(check,{v.split('/')[0] for v in urls.values()}) for k,v in d.items()}
open('research/status.json','w').write(json.dumps(data))
