"""Add playable public @omerdarbaz posts without replacing previous entries."""
import json
import re
import shutil
from pathlib import Path
from urllib.parse import urlsplit

ACCOUNT = "omerdarbaz"
ROOT = "https://www.instagram.com/"
FEED = Path("data/videos.json")


def discover(html):
    from html import unescape
    markup = unescape(html).replace(chr(92), '')
    codes = re.findall(r'"(?:shortcode|code)"\s*:\s*"([\w-]{10,12})"', markup, re.ASCII)
    codes.extend(re.findall(r'href=["\x27](?:https://www\.instagram\.com)?/(?:omerdarbaz/)?(?:reels?|p)/([\w-]{10,12})(?=[/?#"\x27])', markup, re.ASCII))
    return list(dict.fromkeys(codes))[:24]


def inspect_post(browser, code):
    page = browser.new_page()
    responses = []
    page.on("response", lambda r: responses.append(r) if r.request.resource_type == "image" else None)
    try:
        response = page.goto(f"{ROOT}p/{code}/embed/captioned/", wait_until="domcontentloaded")
        if response.status != 200:
            raise ValueError("Instagram unavailable")
        page.locator('[aria-label="Play"]').first.wait_for(timeout=7000)
        text = page.locator("body").inner_text().strip()
        linked = page.evaluate("()=>Array.from(document.links,a=>a.pathname)")
        if text.splitlines()[0].strip().lstrip("@").lower() != ACCOUNT or f"/{ACCOUNT}/" not in linked:
            raise ValueError("Account mismatch")
        caption = text.rsplit("\n"+ACCOUNT+"\n",1)[-1].strip().splitlines()[0]
        title = caption.split('#')[0].strip()
        if len(title)>85:
            title = title[:85].rsplit(' ',1)[0]+'…'
        if len(title)<5 or title==ACCOUNT:
            title = "Ömer Darbaz’dan yeni video"
        page.wait_for_timeout(1200)
        urls = page.evaluate("""()=>Array.from(document.images)
          .filter(i=>i.naturalWidth>=300 && i.naturalHeight>=i.naturalWidth)
          .map(i=>i.currentSrc)""")
        for img in responses:
            if img.url not in urls or not (urlsplit(img.url).hostname or '').endswith(('.cdninstagram.com','.fbcdn.net')):
                continue
            data = img.body()
            if data.startswith(b'\xff\xd8') and data.endswith(b'\xff\xd9') and len(data)<2500000:
                return title, data
        raise ValueError("No usable cover")
    finally:
        page.close()


def main():
    from playwright.sync_api import sync_playwright
    rows = json.loads(FEED.read_text())
    seen = {r['url'].rstrip('/').split('/')[-1] for r in rows}
    additions = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"))
        page = browser.new_page()
        page.goto(f'{ROOT}{ACCOUNT}/embed/', wait_until="domcontentloaded")
        page.wait_for_timeout(3500)
        codes = discover(page.content())
        links = page.locator('a[href]').evaluate_all('(links) => links.map(a=>a.href)')
        codes = list(dict.fromkeys(codes + discover(' '.join(f'href="{url}"' for url in links))))[:24]
        if not codes or ACCOUNT not in page.locator("body").inner_text().lower():
            raise RuntimeError("Profile unavailable, retaining saved videos")
        page.close()
        print(len(codes), "public profile items")
        # Validate one known video on quiet days to detect embed changes.
        candidates = [c for c in codes if c not in seen] or [c for c in codes if c in seen][:1]
        passed = 0
        for code in candidates:
            try:
                title, data = inspect_post(browser, code)
            except Exception as exc:
                print(code, type(exc).__name__, str(exc).splitlines()[0][:100])
                continue
            passed += 1
            if code in seen:
                continue
            path = Path("covers") / (code+".jpg")
            path.write_bytes(data)
            additions.append(dict(url=f"{ROOT}reel/{code}/",cover=str(path),title=title))
        browser.close()
        if not passed:
            raise RuntimeError("No video confirmed. Saved list unchanged.")
    if additions:
        temp = FEED.with_suffix('.tmp')
        temp.write_text(json.dumps(additions+rows,ensure_ascii=False,indent=2)+'\n')
        temp.replace(FEED)
    print(len(additions), "new videos")
    import os
    if summary := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as report:
            print("## @omerdarbaz video kontrolü", file=report)
            print(f"\nProfilde görünen gönderi sayısı {len(codes)}. "
                  f"Yeni video sayısı {len(additions)}. "
                  f"Listede {len(rows)+len(additions)} video var.", file=report)
            rejected = len(candidates)-passed
            if rejected:
                print(f"\nDoğrulanamayan aday sayısı {rejected}. Ayrıntılar çalışma kaydında.", file=report)


if __name__ == "__main__":
    main()
