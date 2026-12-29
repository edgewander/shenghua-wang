#!/usr/bin/env node
/* Real Chromium verification for the bilingual personal homepage.
 * Run from the repository root: node tools/verify_home.mjs [output-dir]
 * Uses CDP directly (no npm dependencies) and writes screenshots + metrics JSON.
 */
import { spawn } from 'child_process';
import fs from 'fs';
import os from 'os';
import path from 'path';

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '..');
const OUT = path.resolve(process.argv[2] || path.join(os.tmpdir(), 'homepage-verification'));
fs.mkdirSync(OUT, { recursive: true });

const CHROME = process.env.CHROME_PATH || [
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
].find(p => fs.existsSync(p));
if (!CHROME) throw new Error('Chromium/Chrome not found; set CHROME_PATH');

const PORT = 9471;
const BASE = `http://127.0.0.1:${PORT}/`;
const PY = process.platform === 'win32' ? 'python' : 'python3';
const server = spawn(PY, ['-m', 'http.server', String(PORT), '--bind', '127.0.0.1'], { cwd: ROOT, stdio: 'ignore' });
await new Promise(r => setTimeout(r, 800));

async function target(id) {
  const profile = path.join(os.tmpdir(), `home-verify-profile-${id}-${process.pid}`);
  const proc = spawn(CHROME, ['--headless=new', '--disable-gpu', '--no-sandbox', '--disable-dev-shm-usage',
    `--user-data-dir=${profile}`, `--remote-debugging-port=${PORT + 1 + id}`, '--window-size=1440,900', 'about:blank'], { stdio: 'ignore' });
  let wsUrl;
  for (let i = 0; i < 80; i++) {
    try { const j = await (await fetch(`http://127.0.0.1:${PORT + 1 + id}/json/list`)).json();
      const p = j.find(t => t.type === 'page'); if (p) { wsUrl = p.webSocketDebuggerUrl; break; } }
    catch { await new Promise(r => setTimeout(r, 150)); }
  }
  if (!wsUrl) throw new Error('CDP target unavailable');
  const ws = new WebSocket(wsUrl);
  await new Promise(r => ws.addEventListener('open', r));
  let seq = 0; const pending = new Map();
  ws.addEventListener('message', e => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } });
  const send = (method, params = {}) => new Promise((res, rej) => { const i = ++seq; pending.set(i, m => m.error ? rej(m.error) : res(m.result)); ws.send(JSON.stringify({ id: i, method, params })); });
  const evalJS = async expression => (await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })).result.value;
  return { ws, send, evalJS, proc, profile };
}

const results = [];
let id = 0;
for (const lang of ['zh', 'en']) {
  for (const [width, height] of [[1440, 900], [390, 844]]) {
    const tag = `${lang}-${width}`;
    const { ws, send, evalJS, proc, profile } = await target(++id);
    await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable');
    await send('Network.setCacheDisabled', { cacheDisabled: true });
    await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: width < 600 });
    const images = new Map(); const errors = []; const failures = [];
    ws.addEventListener('message', e => {
      const m = JSON.parse(e.data);
      if (m.method === 'Network.responseReceived' && m.params.type === 'Image') {
        images.set(m.params.requestId, { url: m.params.response.url, status: m.params.response.status, bytes: 0 });
        if (m.params.response.status >= 400) failures.push(`${m.params.response.status} ${m.params.response.url}`);
      } else if (m.method === 'Network.loadingFinished' && images.has(m.params.requestId)) {
        images.get(m.params.requestId).bytes = m.params.encodedDataLength || 0;
      } else if (m.method === 'Runtime.exceptionThrown') {
        errors.push(m.params.exceptionDetails.text);
      } else if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') {
        errors.push(m.params.args.map(a => a.value || a.description).join(' '));
      }
    });
    await send('Page.navigate', { url: BASE + (lang === 'en' ? 'en/index.html' : 'index.html') });
    await new Promise(r => setTimeout(r, 2000));
    const phase1Bytes = [...images.values()].reduce((a, i) => a + i.bytes, 0);
    await evalJS("document.documentElement.style.scrollBehavior='auto'");

    // Structural assertions
    const structure = await evalJS(`(() => ({
      films: document.querySelectorAll('.film-entry').length,
      issues: document.querySelectorAll('.issue-card:not(.issue-pending)').length,
      shirts: document.querySelectorAll('[data-gallery="shirt"]').length,
      phones: document.querySelectorAll('[data-gallery="phone"]').length,
      wip: document.querySelectorAll('#wip .wip-item').length,
      projects: document.querySelectorAll('#projects article').length,
      pending: document.querySelectorAll('.wip-pending').length,
      navWip: document.querySelectorAll('.masthead nav a[href="#wip"]').length,
      pdfLabel: document.querySelector('[data-pdf]')?.textContent.trim(),
      imgTags: document.querySelectorAll('img').length,
      withSrcset: [...document.querySelectorAll('img')].filter(i => i.hasAttribute('srcset') && i.hasAttribute('sizes')).length,
      lightboxOriginals: [...document.querySelectorAll('[data-image]')].every(b => !/-\d+w\.webp$/.test(b.dataset.image || '')),
      scrollWidth: document.documentElement.scrollWidth, innerWidth,
      scrollHeight: document.documentElement.scrollHeight,
      overflow: [...document.querySelectorAll('body *')].filter(e => { const r = e.getBoundingClientRect(); return r.right > innerWidth + 1 || r.left < -1; }).length,
      navOverflow: (() => { const n = document.querySelector('.masthead nav'); return n ? n.scrollWidth - n.clientWidth : 0; })()
    }))()`);

    // Slideshow: auto-advance, pause, resume, off-screen stop
    const slideshow = {};
    await evalJS("document.getElementById('journeys').scrollIntoView({behavior:'instant',block:'center'})");
    await new Promise(r => setTimeout(r, 350));
    slideshow.first = await evalJS("document.querySelector('.journey-slides img.active')?.getAttribute('src') || document.querySelector('.journey-slides img.active')?.getAttribute('data-src')");
    await new Promise(r => setTimeout(r, 5600));
    slideshow.afterAuto = await evalJS("document.querySelector('.journey-slides img.active')?.getAttribute('src') || document.querySelector('.journey-slides img.active')?.getAttribute('data-src')");
    slideshow.autoAdvanced = slideshow.afterAuto !== slideshow.first;
    await evalJS("document.querySelector('.journey-pause').click()");
    slideshow.pausedAt = await evalJS("document.querySelector('.journey-slides img.active')?.getAttribute('src')");
    slideshow.pressed = await evalJS("document.querySelector('.journey-pause').getAttribute('aria-pressed')");
    await new Promise(r => setTimeout(r, 5600));
    slideshow.afterPause = await evalJS("document.querySelector('.journey-slides img.active')?.getAttribute('src')");
    slideshow.pauseHeld = slideshow.afterPause === slideshow.pausedAt;
    await evalJS("document.querySelector('.journey-pause').click()");
    await new Promise(r => setTimeout(r, 5600));
    slideshow.afterResume = await evalJS("document.querySelector('.journey-slides img.active')?.getAttribute('src')");
    slideshow.resumed = slideshow.afterResume !== slideshow.pausedAt;
    // Scroll away and confirm slideshow stops
    await evalJS("document.getElementById('top').scrollIntoView({behavior:'instant'})");
    await new Promise(r => setTimeout(r, 350));
    slideshow.offscreenAt = await evalJS("document.querySelector('.journey-slides img.active')?.getAttribute('src')");
    await new Promise(r => setTimeout(r, 5600));
    slideshow.afterOffscreen = await evalJS("document.querySelector('.journey-slides img.active')?.getAttribute('src')");
    slideshow.offscreenStopped = slideshow.afterOffscreen === slideshow.offscreenAt;

    // Verify PDF part URL resolution; range-download signature when part files are present locally.
    const pdf = await evalJS(`(async () => {
      const s=[...document.scripts].map(x=>x.src).find(x=>/site\\.js/.test(x));
      const base=new URL('.',s).href;
      const out=[];
      for (const n of [1,2]) {
        const url=new URL(base+'assets/prison-art-09-part'+n+'.bin',location.href);
        const head=await fetch(url.href,{method:'HEAD'});
        let signature='';
        if(head.ok&&n===1){const r=await fetch(url.href,{headers:{Range:'bytes=0-4'}});signature=(await r.text()).slice(0,5);}
        out.push({part:n,path:new URL(url.pathname,location.origin).pathname,status:head.status,signature,
          pathOk:url.pathname==='/assets/prison-art-09-part'+n+'.bin'});
      }
      return out;
    })()`);

    // Lightbox + gallery navigation
    const lightbox = await evalJS(`(() => {
      const btn=document.querySelector('[data-gallery="shirt"]');
      btn.click();
      const d=document.getElementById('lightbox');
      const opened=d.open;
      const first=d.querySelector('img').getAttribute('src');
      d.querySelector('.next')?.click();
      const second=d.querySelector('img').getAttribute('src');
      d.close();
      return {opened, first, second, navigated: first!==second, closed: !d.open};
    })()`);

    // Internal link integrity (all local href targets exist on the HTTP server)
    const linkCheck = await evalJS(`(async () => {
      const hrefs=[...new Set([...document.querySelectorAll('a[href]')].map(a=>a.getAttribute('href')).filter(h=>h&&!h.startsWith('#')&&!h.startsWith('http')&&!h.startsWith('mailto:')))];
      const bad=[];
      for(const h of hrefs){const u=new URL(h,location.href);const r=await fetch(u.href,{method:'HEAD'});if(!r.ok)bad.push(r.status+' '+h);}
      return {checked:hrefs.length,bad};
    })()`);

    // Full scroll to trigger all lazy images, then measure total image bytes
    const docH = await evalJS('document.documentElement.scrollHeight');
    for (let y = 0; y <= docH; y += Math.round(height * 0.7)) {
      await evalJS(`window.scrollTo(0,${y})`);
      await new Promise(r => setTimeout(r, 90));
    }
    await new Promise(r => setTimeout(r, 1200));
    const fullBytes = [...images.values()].reduce((a, i) => a + i.bytes, 0);
    const loadedImgs = await evalJS(`(() => {
      const imgs=[...document.querySelectorAll('img[src]')];
      return {total:imgs.length, loaded:imgs.filter(i=>i.complete&&i.naturalWidth>0).length,
        srcset:imgs.filter(i=>i.hasAttribute('srcset')).length,
        aspectDrift:imgs.filter(i=>i.complete&&i.naturalWidth>0&&getComputedStyle(i).objectFit!=='contain'&&Math.abs((i.getBoundingClientRect().width/Math.max(1,i.getBoundingClientRect().height))-(i.naturalWidth/i.naturalHeight))>0.02).length};
    })()`);

    await evalJS("window.scrollTo({top:0,behavior:'instant'})");
    await new Promise(r => setTimeout(r, 250));
    const vp = await send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(path.join(OUT, `${tag}-viewport.png`), Buffer.from(vp.data, 'base64'));
    await send('Emulation.setDeviceMetricsOverride', { width, height: structure.scrollHeight, deviceScaleFactor: 1, mobile: width < 600 });
    await new Promise(r => setTimeout(r, 800));
    const full = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
    fs.writeFileSync(path.join(OUT, `${tag}-full.png`), Buffer.from(full.data, 'base64'));

    const rec = { tag, lang, width, height, phase1Bytes, fullBytes, imageRequests: images.size,
      ...structure, loadedImgs, slideshow, pdf, lightbox, linkCheck, failures, errors };
    results.push(rec);
    console.log(tag, 'p1=' + (phase1Bytes / 1024).toFixed(0) + 'KB', 'full=' + (fullBytes / 1024).toFixed(0) + 'KB',
      'h=' + structure.scrollHeight, 'srcset=' + loadedImgs.srcset + '/' + loadedImgs.total,
      'overflow=' + structure.overflow, 'slideshow=' + [slideshow.autoAdvanced, slideshow.pauseHeld, slideshow.resumed, slideshow.offscreenStopped],
      'pdf=' + pdf.every(p => p.pathOk && (p.status === 404 || p.status === 200)),
      'links=' + linkCheck.bad.length, 'errs=' + (errors.length + failures.length));
    ws.close(); proc.kill();
    try { fs.rmSync(profile, { recursive: true, force: true }); } catch {}
    await new Promise(r => setTimeout(r, 250));
  }
}
fs.writeFileSync(path.join(OUT, 'metrics.json'), JSON.stringify(results, null, 2));
server.kill();
const ok = results.every(r => r.overflow === 0 && r.navOverflow <= 1 && r.failures.length === 0 && r.errors.length === 0
  && r.linkCheck.bad.length === 0 && r.pdf.every(p => p.pathOk && (p.status === 404 || p.status === 200))
  && r.pdf.some(p => p.signature === '%PDF-')
  && r.slideshow.autoAdvanced && r.slideshow.pauseHeld && r.slideshow.resumed && r.slideshow.offscreenStopped
  && r.lightbox.opened && r.lightbox.navigated && r.lightbox.closed
  && r.withSrcset === r.imgTags - 1 && r.loadedImgs.srcset === r.loadedImgs.total - 1
  && r.lightboxOriginals && r.loadedImgs.aspectDrift === 0 && r.pending === 0 && r.films === 7 && r.issues === 9);
console.log(ok ? 'ALL CHECKS PASSED' : 'SOME CHECKS FAILED');
process.exit(ok ? 0 : 1);
