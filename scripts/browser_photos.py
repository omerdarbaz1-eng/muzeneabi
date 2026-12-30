"""Smoke-test museum routes with all external APIs unavailable."""
import shutil
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check(browser, base, width):
    page = browser.new_page(viewport={'width':width,'height':850})
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.add_init_script("""const nativeFetch=window.fetch;
        window.fetch=(url,options)=>new URL(url,location.href).origin===location.origin
          ?nativeFetch(url,options):Promise.reject(Error('External API offline'))""")
    page.goto(base+'/#museum/design-museum')
    page.locator('.museum-photo img').first.wait_for(timeout=5000)
    assert page.locator('.museum-photo img').count()==4
    page.click('#home')
    page.fill('#q','Tasarım Müzesi')
    page.press('#q','Enter')
    page.wait_for_url('**/#museum/design-museum')
    result=page.evaluate("""async()=>{
      let count=0
      for(const r of museums){
        localShow(r)
        const expected=[r,...(r.architecture||[])].filter(x=>x.photo)
        const images=[...out.querySelectorAll('.museum-photo img')]
        if(images.length!==expected.length)throw Error(r.id)
        for(const [i,img] of images.entries()){
          img.loading='eager'
          await img.decode()
          const p=expected[i].photo
          if(img.getAttribute('src')!==p.src || img.naturalWidth!==p.width ||
             img.naturalHeight!==p.height || img.alt!==p.alt)throw Error(r.id)
          count++
        }
        if(images.length && document.documentElement.scrollWidth>innerWidth)throw Error(r.id)
      }
      return count
    }""")
    assert not errors,errors
    print(width,result,'images decoded')
    page.close()


if __name__=='__main__':
    with ThreadingHTTPServer(('127.0.0.1',0),Quiet) as server, sync_playwright() as playwright:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=playwright.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('google-chrome'))
        for width in [390,1200]:
            check(browser,'http://127.0.0.1:'+str(server.server_port),width)
        browser.close()
        server.shutdown()
