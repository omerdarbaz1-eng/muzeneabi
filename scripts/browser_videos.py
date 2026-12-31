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
    frame=page.locator('#player iframe')
    card=page.locator('#home-videos .preview')
    def selected():
        return card.get_attribute('data-video')
    first=selected()
    page.reload()
    second=selected()
    assert {first,second} == {'https://www.instagram.com/p/abcdefgh/embed/',
        'https://www.youtube-nocookie.com/embed/abcdefghijk?playsinline=1&rel=0'}
    page.click('[aria-label="Sonraki video"]')
    assert selected()==first
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert frame.count()==0
    card.click()
    assert frame.get_attribute('src')==first
    page.keyboard.press('Escape')
    frame.wait_for(state='detached')
    page.fill('#q','British Museum')
    page.press('#q','Enter')
    page.wait_for_url('**/#museum/british-museum')
    assert frame.count()==0
    assert 'Rosetta' in page.locator('.feature').first.inner_text()
    page.reload()
    page.locator('.feature').first.wait_for()
    assert frame.count()==0
    page.click('#home')
    assert selected()==second
    videos.clear()
    page.reload()
    page.wait_for_load_state('networkidle')
    assert not page.locator('#home-videos').is_visible()
    videos.extend(json.loads(Path('data/videos.json').read_text()))
    if len(videos)>1:
        page.reload()
        seen=[]
        for _ in videos:
            seen.append(selected())
            assert card.locator('img').evaluate('async i=>{await i.decode();return i.naturalWidth>0}')
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            card.click()
            assert frame.get_attribute('src')==seen[-1]
            page.click('#player button')
            frame.wait_for(state='detached')
            page.click('[aria-label="Sonraki video"]')
        assert len(set(seen))==len(videos)
        assert selected()!=seen[-1]
        page.click('[aria-label="Önceki video"]')
        assert selected()==seen[-1]
        upcoming=[]
        for _ in videos:
            page.reload()
            upcoming.append(selected())
        assert len(set(upcoming))==len(videos) and upcoming[0]!=seen[-1]
        print(len(seen),'unique configured embeds cycled')
        page.mouse.move(0,0)
        page.clock.install()
        page.reload()
        before=selected()
        page.clock.fast_forward(12500)
        after=selected()
        assert before != after, 'Idle preview did not rotate'
        page.click('[aria-label="Otomatik geçişi durdur"]')
        page.mouse.move(0,0)
        page.clock.fast_forward(25000)
        assert selected()==after
        page.reload()
        after=selected()
        page.clock.fast_forward(13000)
        assert selected()==after
        page.click('[aria-label="Otomatik geçişi başlat"]')
        page.mouse.move(0,0)
        page.locator('#q').focus()
        page.clock.fast_forward(13000)
        assert selected()==after
        card.click()
        page.clock.fast_forward(13000)
        assert selected()==after and frame.get_attribute('src')==after
        page.keyboard.press('Escape')
        frame.wait_for(state='detached')
        videos.insert(0,'https://www.instagram.com/reel/LIVEtest123/')
        page.locator('#q').focus()
        with page.expect_response(base+'/data/videos.json') as fresh:
            page.clock.fast_forward(16*60*1000)
        fresh.value.finished()
        page.wait_for_load_state('networkidle')
        assert selected()==after
        page.click('[aria-label="Sonraki video"]')
        assert '/LIVEtest123/' in selected()
        page.emulate_media(reduced_motion='reduce')
        page.reload()
        still=selected()
        page.clock.fast_forward(13000)
        assert selected()==still
        videos.insert(0,'https://www.instagram.com/reel/NEWtest1234/')
        page.reload()
        assert '/NEWtest1234/' in selected()
        print('Idle rotation, pause, search, playback, reduced motion and new item passed')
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
