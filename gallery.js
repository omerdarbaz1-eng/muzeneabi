function opinions(r){
 const list=(r.visitorNotes||[]).slice().sort((a,b)=>b.score-a.score).slice(0,4)
 return list.length?'<article class="opinions"><h3>Gidenler ne diyor?</h3>'+list.map(({score,text:msg,source})=>'<div><p>'+esc(msg)+'</p><small>' +link(source,'Reddit')+' · +'+score.toLocaleString('tr-TR')+' puan · Özet</small></div>').join('')+'</article>':''
}
function figure(src,title,url){
 return '<figure><img src="'+esc(src)+'" alt="'+esc(title)+'"><figcaption>'+link(url,title)+'</figcaption></figure>'
}
function stopGuide(stop){
 if(!stop.guide)return ''
 const date=new Date(stop.guideCheckedDate+'T00:00:00Z').toLocaleDateString('tr-TR',{timeZone:'UTC',day:'numeric',month:'long',year:'numeric'})
 const location=stop.room ? '<small class="room">Salon '+esc(stop.room)+' · '+esc(date)+' tarihinde doğrulandı</small>' : ''
 return location+link(stop.guide,stop.room?'Güncel salon bilgisi':'Müzenin rehberi')
}
function gallery(r={}){
 const f=r.highlight
 let html=''
 if(f){
 const [title,body,history,url]=r.story||[f.title,f.description]
 html='<section class="feature">'+figure(f.image,title,f.source)+'<div><h4>'+esc(title)+'</h4><p>'+esc(body)+'</p>'+(history?'<details><summary>Bu eser buraya nasıl geldi?</summary><p>'+esc(history)+'</p>'+link(url,'Eserin hikâyesi')+'</details>':'')+stopGuide(f)+'</div></section>'
 }
 const stops = r.stops || r.architecture || []
 for(const stop of stops){
   const history=stop.history ? '<details><summary>Hikâyesi</summary><p>'+esc(stop.history)+'</p></details>' : ''
   const source=stopGuide(stop)
   html+='<section class="feature">'+museumPhoto(stop,true)+'<div><h4>'+esc(stop.title)+'</h4><p>'+esc(stop.text)+'</p>'+history+source+'</div></section>'
 }
 const curated=html ? '<article class="gallery"><h3>Görmeden çıkma</h3>'+(r.openStopArea?'<p>'+esc(r.openStopArea)+'</p>':'')+html+'</article>' : ''
 const more=stops.length ? '' : '<article class="gallery" hidden><h3>Koleksiyondan</h3><small>Bu eserler ziyaret gününde sergide olmayabilir.</small><div id="works" data-main="'+(f?'1':'')+'"></div></article>'
 return curated+more+opinions(r)
}
function emptyGallery(t){
 if(t===seq && $('works'))$('works').parentElement.hidden=true
}
async function loadWorks(id,t){
 try{
 const rows=await sparql('SELECT DISTINCT ?item ?itemLabel ?image WHERE { ?item wdt:P195 wd:'+id+'; wdt:P18 ?image. SERVICE wikibase:label {bd:serviceParam wikibase:language "tr,en".} } LIMIT 12')
 if(t!==seq)return
 const el=$('works'),seen=new Set(),pics=[]
 for(const r of rows){
 const title=r.itemLabel.value,file=decodeURIComponent(r.image.value.split('/').pop())
 if(!title||/^Q\d+$/.test(title)||seen.has(title)||seen.has(file)||!file.match(/\.(png|jpe?g|webp|tiff?)$/i))continue
 if(el.dataset.main==='1'&&/rosetta stone|rosetta taşı|laughing cavalier|sunflowers|ayçiçekleri|gülen şövalye/i.test(title))continue
 seen.add(title);seen.add(file)
 const src='https://commons.wikimedia.org/wiki/Special:FilePath/'+enc(file)+'?width=640'
 const box=document.createElement('div')
 box.innerHTML=figure(src,title,'https://commons.wikimedia.org/wiki/File:'+enc(file))
 const img=box.querySelector('img')
 pics.push(img.decode().then(()=>box.firstElementChild).catch(()=>null))
 if(pics.length===6)break
 }
 const loaded=(await Promise.all(pics)).filter(Boolean)
 if(t!==seq)return
 if(!loaded.length)return emptyGallery(t)
 el.replaceChildren(...loaded)
 el.parentElement.hidden=false
 }catch{emptyGallery(t)}
}
