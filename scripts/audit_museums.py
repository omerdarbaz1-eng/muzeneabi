import json, re, concurrent.futures, urllib.request, urllib.parse, urllib.robotparser, hashlib, datetime, html
from pathlib import Path
from html.parser import HTMLParser

class Visible(HTMLParser):
    def __init__(self):
        super().__init__(); self.skip=0; self.parts=[]
    def handle_starttag(self, tag, attrs):
        if tag in ('script','style'): self.skip+=1
    def handle_endtag(self, tag):
        if tag in ('script','style'): self.skip=max(0,self.skip-1)
    def handle_data(self, data):
        if not self.skip and data.strip(): self.parts.append(data.strip())

AGENT='MuseumCatalogueAudit/1.0'
def fetch(url):
    if urllib.parse.urlsplit(url).scheme != 'https': raise ValueError('HTTPS required')
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':AGENT}),timeout=12) as r:
        return r.read(1500000).decode(r.headers.get_content_charset() or 'utf-8',errors='replace')
def inspect(url):
    try:
        u=urllib.parse.urlsplit(url)
        if u.scheme!='https' or not u.hostname: raise ValueError('invalid URL')
        robots=urllib.robotparser.RobotFileParser()
        robots.parse(fetch(u.scheme+'://'+u.netloc+'/robots.txt').splitlines())
        if not robots.can_fetch(AGENT,url): return {'status':'robots-disallowed'}
        parser=Visible(); parser.feed(fetch(url))
        lines=parser.parts
        hits=[s[:300] for s in lines if re.search(r'£|opening hours|admission|free entry|last entry|closed|opening times',s,re.I)]
        return {'status':'fetched','fingerprint':hashlib.sha256('\n'.join(hits).encode()).hexdigest(),'evidence':hits[:35]}
    except Exception as e: return {'status':'unavailable','reason':str(e)[:200]}

def main():
    data=json.loads(Path('data/london.json').read_text())
    ids=[x['id'] for x in data]
    if len(set(ids))!=len(ids): raise ValueError('Duplicate museum IDs')
    urls=sorted({x[k] for x in data for k in ('source','other') if isinstance(x.get(k),str) and x[k].startswith('https://')})
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results=dict(zip(urls,pool.map(inspect,urls)))
    report=[]
    for x in data:
        report.append({'id':x['id'],'name':x['name'],'missing':[k for k in ('price','hours','addr','building','detail','pass') if not x.get(k)],'current_price':x.get('price'),'current_hours':x.get('hours'),'sources':[{ 'url':x[k],**results.get(x[k],{'status':'unavailable'})} for k in ('source','other') if x.get(k)]})
    Path('museum-audit.json').write_text(json.dumps({'date':datetime.datetime.now(datetime.timezone.utc).isoformat(),'count':len(data),'records':report},ensure_ascii=False,indent=2))
    print(f'Audited {len(data)} records; {sum(v["status"]=="fetched" for v in results.values())}/{len(urls)} source URLs fetched. Evidence requires review; catalogue unchanged.')
if __name__=='__main__': main()
