from pathlib import Path
from PIL import Image
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
import hashlib, shutil, subprocess, sys, time, json
from urllib.parse import urlsplit
root = Path.cwd()
out = root / 'preview-output'
site = out / 'site'
out.mkdir(exist_ok=True)
shutil.copytree(root, site, ignore=shutil.ignore_patterns('.git', 'preview-output', '.github'), dirs_exist_ok=True)
generated = site / 'assets' / 'responsive'
generated.mkdir(exist_ok=True)
for name in ('index.html', 'en/index.html'):
    page = site / name
    soup = BeautifulSoup(page.read_text(), 'html.parser')
    for img in soup.select('img[src]'):
        src = img['src']
        original = (page.parent / src).resolve()
        if not original.is_file() or original.suffix.lower() not in ('.webp','.jpg','.jpeg','.png'):
            continue
        if 'qr-' in original.name or 'portrait' in original.name:
            continue
        with Image.open(original) as im:
            if im.width < 480: continue
            digest = hashlib.sha256(original.read_bytes()).hexdigest()[:16]
            candidates = []
            for w in sorted(set(min(im.width, w) for w in (240,480,760,1024))):
                target = generated / f'{digest}-{w}w.webp'
                if not target.exists():
                    im.resize((w,round(im.height*w/im.width)),Image.Resampling.LANCZOS).save(target,'WEBP',quality=82)
                prefix = '../' if name.startswith('en/') else ''
                candidates.append(f'{prefix}assets/responsive/{target.name} {w}w')
            img['srcset'] = ', '.join(candidates)
            img['sizes'] = '(max-width: 620px) 90vw, 540px' if img.find_parent(class_='film-entry') or img.find_parent(class_='journey-slides') else '(max-width: 620px) 45vw, 280px'
    page.write_text(str(soup),encoding='utf-8')
server = subprocess.Popen([sys.executable,'-m','http.server','8765','--bind','127.0.0.1'],cwd=site,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    time.sleep(1)
    results=[]
    with sync_playwright() as p:
        browser=p.chromium.launch()
        for lang in ('','en/'):
            for width,height in ((1440,900),(390,844)):
                page=browser.new_page(viewport={'width':width,'height':height})
                errors=[]
                page.on('pageerror',lambda e: errors.append(str(e)))
                page.on('response',lambda r: errors.append(f'{r.status} {r.url}') if r.status>=400 and '127.0.0.1' in r.url else None)
                page.goto('http://127.0.0.1:8765/'+lang)
                assert page.locator('.film-entry').count()==7
                assert page.locator('[data-gallery="shirt"]').count()==3
                assert page.locator('[data-gallery="phone"]').count()==3
                assert page.locator('a[href="#wip"]').count()==1
                assert page.locator('.wip-pending').count()==0
                page.locator('#journeys').scroll_into_view_if_needed()
                first=page.locator('.journey-slides img.active').get_attribute('src')
                page.wait_for_function('(first) => document.querySelector(".journey-slides img.active").getAttribute("src") !== first',arg=first,timeout=20000)
                page.locator('.journey-pause').click()
                paused=page.locator('.journey-slides img.active').get_attribute('src')
                page.wait_for_timeout(5500)
                assert page.locator('.journey-slides img.active').get_attribute('src')==paused
                for y in range(0,page.locator('body').evaluate('(el)=>el.scrollHeight'),600):
                    page.evaluate('(y)=>window.scrollTo(0,y)',y)
                    page.wait_for_timeout(120)
                page.wait_for_timeout(1500)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
                assert not errors, errors
                page.screenshot(path=str(out/f'{lang.replace("/","") or "zh"}-{width}.png'),full_page=True)
                results.append({'language':lang or 'zh','width':width,'errors':errors})
                page.close()
        browser.close()
    (out/'results.json').write_text(json.dumps(results,indent=2))
finally:
    server.terminate()
