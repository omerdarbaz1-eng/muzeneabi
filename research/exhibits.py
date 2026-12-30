import re,json,concurrent.futures,time
from bs4 import BeautifulSoup
from audit_museums import fetch,AGENT
from urllib.robotparser import RobotFileParser
from urllib.parse import urlsplit
from urllib.error import HTTPError
urls=dict(enumerate('''www.ltmuseum.co.uk/visit
www.ltmuseum.co.uk/visit/museum-guide
www.ltmuseum.co.uk/visit/museum
www.iwm.org.uk/visits/iwm-london
www.iwm.org.uk/events/witnesses-to-war
www.iwm.org.uk/history/10-must-see-objects-at-iwm-london
www.sherlock-holmes.co.uk/
www.sherlock-holmes.co.uk/plan-your-visit/access-information/
www.sherlock-holmes.co.uk/about-the-museum/
www.londonmuseum.org.uk/docklands/
www.londonmuseum.org.uk/docklands/visit/
www.londonmuseum.org.uk/docklands/permanent-galleries/
www.londonmuseum.org.uk/docklands/permanent-galleries/sailortown/
www.londonmuseum.org.uk/docklands/permanent-galleries/london-sugar-slavery/
www.npg.org.uk/visit/
www.npg.org.uk/collections/search/portrait/mw11574/William-Shakespeare
www.npg.org.uk/collections/search/portrait/mw00230/Jane-Austen
www.npg.org.uk/collections/search/portrait/mw02079/Queen-Elizabeth-I-The-Ditchley-portrait
www.npg.org.uk/collections/search/portrait/mw03078/King-Henry-VII
www.npg.org.uk/visit/building/
www.npg.org.uk/visit/plan-your-visit'''.splitlines()))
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
            out[n]=[url,soup.title.get_text(strip=True)[:90],re.findall(r'(?i)(?:not on display|on display|room [0-9]{1,3}|sitting room|fireplace|Watson|warehouse|sailortown|sugar|spitfire|harrier|rocket|atrium|guns|omnibus|locomotive|bus |staircase|entrance|on view|closed for|closed until|on loan|not currently)[^|]{0,42}',text)[:15]]
        except Exception:pass
    return out
with concurrent.futures.ThreadPoolExecutor(6) as pool:
    data={k:v for d in pool.map(check,{v.split('/')[0] for v in urls.values()}) for k,v in d.items()}
open('research/guides.json','w').write(json.dumps(data))

