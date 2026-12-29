(() => {
  const header = document.querySelector('.masthead');
  function syncScrollPadding() {
    if (!header) return;
    document.documentElement.style.scrollPaddingTop = Math.ceil(header.getBoundingClientRect().height) + 16 + 'px';
  }
  addEventListener('resize', syncScrollPadding);
  if ('ResizeObserver' in window && header) new ResizeObserver(syncScrollPadding).observe(header);
  syncScrollPadding();
  // Mark the current homepage section without changing the URL or scroll position.
  const sectionLinks = [...document.querySelectorAll('.home-page .masthead nav a[href^="#"]')]
    .map(link => ({link, section: document.getElementById(link.hash.slice(1))}))
    .filter(item => item.section);
  if (sectionLinks.length) {
    let scheduled = false;
    function updateSection() {
      scheduled = false;
      const line = (header?.getBoundingClientRect().bottom || 0) + 32;
      let current = null;
      sectionLinks.forEach(item => {if(item.section.getBoundingClientRect().top <= line) current=item.link;});
      if(window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 4)
        current=sectionLinks.at(-1).link;
      sectionLinks.forEach(({link}) => {
        if(link===current) link.setAttribute('aria-current','location');
        else link.removeAttribute('aria-current');
      });
    }
    function scheduleSection() {if(!scheduled){scheduled=true;requestAnimationFrame(updateSection)}}
    addEventListener('scroll',scheduleSection,{passive:true});
    addEventListener('resize',scheduleSection);
    if('ResizeObserver' in window) new ResizeObserver(scheduleSection).observe(document.body);
    updateSection();
  }

  // Fetch the two original PDF parts on demand and show size / progress feedback.
  const pdfButtons=[...document.querySelectorAll('[data-pdf]')];
  // Resolve PDF parts relative to site.js so both Chinese and English pages hit /assets/.
  const pdfBase=new URL('.',[...document.scripts].map(s=>s.src).find(src=>/site\.js/.test(src))||location.href).href;
  let pdfPromise, controller;
  async function fetchPart(n, signal, report) {
    const response=await fetch(pdfBase+'assets/prison-art-09-part'+n+'.bin',{signal});
    if(!response.ok) throw Error('PDF fetch failed');
    const declared=Number(response.headers.get('content-length'))||0;
    report(0,declared);
    if(!response.body){const part=await response.arrayBuffer();report(part.byteLength,0);return new Blob([part]);}
    const reader=response.body.getReader(), chunks=[];
    while(true) {
      const {value,done}=await reader.read();
      if(done) break;
      chunks.push(value);
      report(value.byteLength,0);
    }
    return new Blob(chunks);
  }
  function loadPdf(onProgress){
    if(!pdfPromise){
      controller=new AbortController();
      let received=0, total=0;
      const report=(bytes,declared)=>{received+=bytes;total+=declared;onProgress(received,total)};
      pdfPromise=Promise.all([1,2].map(n=>fetchPart(n,controller.signal,report))).then(async parts=>{
        const file=new Blob(parts,{type:'application/pdf'});
        const signature=await file.slice(0,5).text();
        if(file.size<1024 || signature!=='%PDF-') throw Error('PDF integrity check failed');
        return {url:URL.createObjectURL(file),size:file.size};
      }).catch(err=>{controller.abort();pdfPromise=null;throw err});
    }
    return pdfPromise;
  }
  function progressText(en,received,total){
    const mb=(received/1048576).toFixed(1);
    if(!total) return en?'Loading original PDF · '+mb+' MB…':'正在加载原始 PDF · '+mb+' MB…';
    const pct=Math.min(100,Math.floor(received/total*100));
    return en
      ? 'Loading original PDF · '+mb+' / '+(total/1048576).toFixed(1)+' MB · '+pct+'%'
      : '正在加载原始 PDF · '+mb+' / '+(total/1048576).toFixed(1)+' MB · '+pct+'%';
  }
  pdfButtons.forEach(btn=>btn.addEventListener('click',async()=>{
    const en=()=>document.documentElement.lang==='en';
    const read=btn.dataset.pdf==='read';
    const win=read?window.open('about:blank','_blank'):null;
    let winEls=null;
    try{
      if(win&&!win.closed){
        const doc=win.document;
        doc.open();
        doc.write('<!doctype html><html lang="'+(en()?'en':'zh-CN')+'"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+(en()?'Loading PDF':'正在加载 PDF')+'</title><style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#efeee8;color:#1d211e;font:16px/1.7 system-ui,sans-serif}div{padding:24px;text-align:center;max-width:36ch}progress{display:block;width:min(260px,70vw);height:8px;margin:16px auto 0;accent-color:#316047}</style><body><div><p id="msg">'+(en()?'Preparing the original PDF…':'正在准备原始 PDF…')+'</p><progress id="bar" max="100"></progress></div></body></html>');
        doc.close();
        winEls={msg:doc.getElementById('msg'),bar:doc.getElementById('bar')};
      }
    }catch (_) { winEls=null; }
    let status=btn.parentElement.querySelector('.pdf-status');
    if(!status){status=document.createElement('span');status.className='pdf-status';status.setAttribute('role','status');btn.parentElement.append(status)}
    const progress=document.createElement('progress');
    progress.max=100;
    progress.setAttribute('aria-label','PDF 下载进度 / PDF download progress');
    const label=document.createElement('span');
    status.replaceChildren(label,progress);
    let last='';
    const update=(received,total)=>{
      const text=progressText(en(),received,total);
      if(text===last)return;
      last=text;label.textContent=text;
      if(total){progress.value=Math.min(100,Math.floor(received/total*100))}else{progress.removeAttribute('value')}
      if(winEls){try{winEls.msg.textContent=text;if(total)winEls.bar.value=Math.min(100,Math.floor(received/total*100));else winEls.bar.removeAttribute('value')}catch (_){}}
    };
    update(0,0);
    pdfButtons.forEach(b=>b.disabled=true);
    try{
      const {url}=await loadPdf(update);
      if(win&&!win.closed){win.location.replace(url);status.textContent='';}
      else{const a=document.createElement('a');a.href=url;a.download='狱望Ⅸ.pdf';document.body.appendChild(a);a.click();a.remove();status.textContent=en()?'PDF ready.':'PDF 已准备好。';}
    }catch(err){
      if(winEls){try{winEls.msg.textContent=en()?'Unable to load PDF. Please close this tab and try again.':'PDF 加载失败，请关闭此页后重试。';winEls.bar.remove()}catch (_){}}
      else if(win&&!win.closed)win.close();
      status.textContent=en()?'Unable to load PDF. Please try again.':'PDF 加载失败，请重试。';
    }finally{pdfButtons.forEach(b=>b.disabled=false)}
  }));
  // Run the travel slideshow only while visible, respecting reduced motion and pause.
  const journey=document.querySelector('#journeys.journey-feature');
  if(journey){
    const slides=[...journey.querySelectorAll('.journey-slides img')];
    const pause=journey.querySelector('.journey-pause');
    const motion=matchMedia('(prefers-reduced-motion: reduce)');
    let index=0, paused=motion.matches, visible=false, timer=null, generation=0;
    const en=document.documentElement.lang==='en';
    function sync(){
      clearTimeout(timer);generation++;
      if(pause){pause.textContent=paused?'▶':'Ⅱ';pause.setAttribute('aria-pressed',String(paused));pause.setAttribute('aria-label',paused?(en?'Resume':'继续播放'):(en?'Pause':'暂停'));}
      if(!paused&&visible&&!document.hidden&&slides.length>1)timer=setTimeout(advance,5000);
    }
    async function advance(){
      const token=generation;
      const next=(index+1)%slides.length, img=slides[next];
      if(!img.hasAttribute('src'))img.src=img.dataset.src;
      try{await img.decode();}catch(_){if(token===generation)sync();return;}
      if(token!==generation)return;
      slides[index].classList.remove('active');img.classList.add('active');index=next;sync();
    }
    pause?.addEventListener('click',()=>{paused=!paused;sync();});
    if('IntersectionObserver' in window)new IntersectionObserver(entries=>{visible=entries[0].isIntersecting;sync();},{threshold:0.1}).observe(journey);
    else visible=true;
    document.addEventListener('visibilitychange',sync);
    motion.addEventListener?.('change',()=>{paused=motion.matches;sync();});
    sync();
  }
  const box=document.querySelector('#lightbox');
  if (!box) return;
  const boxImage=box.querySelector('img');
  const caption=box.querySelector('p');
  const nav=box.querySelector('.lightbox-nav');
  const prev=box.querySelector('.prev'), next=box.querySelector('.next'), counter=box.querySelector('.lightbox-counter');
  const zooms=[...document.querySelectorAll('.zoom')];
  let gallery=[], index=0, startX=null, preloaded=[];
  function show(i) {
    if(i<0||i>=gallery.length)return;
    index=i;
    const btn=gallery[i];
    boxImage.src=btn.dataset.image;
    boxImage.alt=btn.dataset.caption;
    caption.textContent=btn.dataset.caption;
    // Keep at most two adjacent gallery images ready, never preload the entire gallery.
    preloaded=[gallery[i-1],gallery[i+1]].filter(Boolean).map(neighbour=>{
      const img=new Image();img.src=neighbour.dataset.image;return img;
    });
    if(nav){nav.hidden=gallery.length<2;prev.disabled=i===0;next.disabled=i===gallery.length-1;counter.textContent=(i+1)+' / '+gallery.length}
  }
  zooms.forEach(btn=>btn.addEventListener('click',()=>{
    gallery=btn.dataset.gallery?zooms.filter(b=>b.dataset.gallery===btn.dataset.gallery):[btn];
    show(gallery.indexOf(btn));
    box.showModal();
  }));
  box.addEventListener('close',()=>{preloaded=[]});
  box.querySelector('.close').addEventListener('click',()=>box.close());
  box.addEventListener('click',evt=>{if(evt.target===box)box.close()});
  prev?.addEventListener('click',()=>show(index-1));
  next?.addEventListener('click',()=>show(index+1));
  box.addEventListener('keydown',evt=>{if(evt.key==='ArrowRight')show(index+1);if(evt.key==='ArrowLeft')show(index-1)});
  boxImage.addEventListener('touchstart',evt=>{startX=evt.touches[0].clientX},{passive:true});
  boxImage.addEventListener('touchend',evt=>{if(startX!==null){const dx=evt.changedTouches[0].clientX-startX;if(Math.abs(dx)>50)show(index+(dx<0?1:-1));startX=null;}},{passive:true});
})();

