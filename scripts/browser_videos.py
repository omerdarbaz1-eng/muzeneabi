"""Exercise both players without contacting external accounts."""
from http.server import ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright
import shutil
import json
from pathlib import Path
from browser_photos import Quiet


def test(browser, base):
    page = browser.new_page(viewport={'width': 360, 'height': 760})
    page.set_default_timeout(5000)
    errors = []
    page.on('pageerror', lambda err: errors.append(str(err)))
    videos = ['https://www.youtube.com/shorts/abcdefghijk?feature=share',
              'https://youtu.be/abcdefghijk', 'https://instagram.com/reel/abcdefgh/?igsh=test',
              'https://instagram.com.example.org/p/abcdef/']

    def route(request):
        if request.request.url == base+'/data/videos.json':
            request.fulfill(json=videos)
        elif request.request.url.startswith(base+'/'):
            request.continue_()
        else:
            request.fulfill(content_type='text/html',body='<p>Test</p>')

    page.route('**/*',route)
    page.goto(base)
    frame=page.locator('#home-videos iframe')
    first=frame.get_attribute('src')
    page.reload()
    second=frame.get_attribute('src')
    assert {first,second} == {'https://www.instagram.com/p/abcdefgh/embed/',
        'https://www.youtube-nocookie.com/embed/abcdefghijk?playsinline=1&rel=0'}
    page.click('#home-videos button')
    assert frame.get_attribute('src')==first
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.fill('#q','British Museum')
    page.press('#q','Enter')
    page.wait_for_url('**/#museum/british-museum')
    assert frame.count()==0
    assert 'Rosetta' in page.locator('.feature').inner_text()
    page.reload()
    page.locator('.feature').wait_for()
    assert frame.count()==0
    page.click('#home')
    assert frame.get_attribute('src')==second
    videos.clear()
    page.reload()
    page.wait_for_load_state('networkidle')
    assert not page.locator('#home-videos').is_visible()
    videos.extend(json.loads(Path('data/videos.json').read_text()))
    if len(videos)>1:
        page.reload()
        seen=[]
        for _ in videos:
            seen.append(frame.get_attribute('src'))
            page.click('#home-videos button')
        assert len(set(seen))==len(videos)
        assert frame.get_attribute('src')==seen[0]
        print(len(seen),'unique configured embeds cycled')
    assert not errors,errors
    page.close()
    print('Video rotation and British Museum navigation passed')


if __name__=='__main__':
    with ThreadingHTTPServer(('127.0.0.1',0),Quiet) as server, sync_playwright() as playwright:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=playwright.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('google-chrome'))
        test(browser,'http://127.0.0.1:'+str(server.server_port))
        browser.close()
        server.shutdown()
