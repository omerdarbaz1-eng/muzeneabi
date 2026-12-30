import re,json,concurrent.futures,time
from bs4 import BeautifulSoup
from audit_museums import fetch,AGENT
from urllib.robotparser import RobotFileParser
from urllib.parse import urlsplit
from urllib.error import HTTPError
urls={
 96:'www.sciencemuseum.org.uk/see-and-do/energy-hall',97:'www.sciencemuseum.org.uk/see-and-do/flight',
 59:'www.rmg.co.uk/national-maritime-museum/attractions/prince-fredericks-barge',
 58:'www.rmg.co.uk/national-maritime-museum/attractions/great-map',
 99:'www.ltmuseum.co.uk/visit/museum-guide',100:'www.ltmuseum.co.uk/visit/museum',
 75:'www.hrp.org.uk/kensington-palace/whats-on/the-kings-staircase/',
 73:'www.hrp.org.uk/kensington-palace/whats-on/the-sunken-garden/',
 89:'ornc.org/explore-whats-here/painted-hall/',
 91:'ornc.org/explore-whats-here/chapel/',
 70:'www.stpauls.co.uk/visit',
 21:'www.rmg.co.uk/cutty-sark',17:'www.rmg.co.uk/royal-observatory',
 62:'www.rmg.co.uk/queens-house',77:'chiswickhouseandgardens.org.uk/explore/the-gardens/',
 8:'www.kew.org/kew-gardens/whats-in-the-gardens/temperate-house',
 19:'www.rmg.co.uk/cutty-sark/attractions/figureheads',
 9:'www.kew.org/kew-gardens/whats-in-the-gardens/palm-house',
 42:'www.nationalgallery.org.uk/paintings/hans-holbein-the-younger-the-ambassadors',
 43:'www.nationalgallery.org.uk/paintings/joseph-mallord-william-turner-the-fighting-temeraire',
 60:'www.nationalgallery.org.uk/paintings/vincent-van-gogh-sunflowers',
 45:'www.nhm.ac.uk/visit/galleries-and-museum-map/hintze-hall.html',
 48:'www.vam.ac.uk/collections/cast-courts'}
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
            out[n]=[url,soup.title.get_text(strip=True)[:90],re.findall(r'(?i)(?:not on display|on display|room [0-9]{1,3}|bequeathed|bought|acquired|purchased|given by|bequest|closed for|closed until|on loan|not currently)[^|]{0,42}',text)[:10]]
        except Exception:pass
    return out
with concurrent.futures.ThreadPoolExecutor(6) as pool:
    data={k:v for d in pool.map(check,{v.split('/')[0] for v in urls.values()}) for k,v in d.items()}
open('research/guides.json','w').write(json.dumps(data))

