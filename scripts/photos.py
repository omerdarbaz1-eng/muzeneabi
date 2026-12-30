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
def title(name):
    url='https://en.wikipedia.org/wiki/'+name.replace(' ','_')
    soup=BeautifulSoup(get(url).content,'html.parser')
    return [img.get('src') for img in soup.select('table.infobox img')][:5]
d={}
for url in ['https://en.wikipedia.org/w/api.php?action=query&titles=Design_Museum&prop=pageimages&format=json','https://en.wikipedia.org/wiki/Design_Museum','https://commons.wikimedia.org/w/api.php?action=query&titles=File:Example.jpg&prop=imageinfo&iiprop=extmetadata&format=json']:
    try:
        d[url]=title('Design Museum') if 'wiki/' in url else get(url).text[:300]
    except Exception as e:d[url]=str(e)
(out/'test.json').write_text(json.dumps(d))
