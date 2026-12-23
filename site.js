(() => {
  const elements = [...document.querySelectorAll('[data-en]')];
  // Translate text nodes in place; keep bilingual heading spans and their attributes.
  const originals = elements.map(el => {
    const node = [...el.childNodes].find(n => n.nodeType === Node.TEXT_NODE && n.textContent.trim());
    return {node, text: node?.textContent};
  });
  const images = [...document.querySelectorAll('[data-alt-en]')];
  const alts = images.map(el => el.alt);
  const languages = [...document.querySelectorAll('[data-lang]')];
  const originalTitle = document.title;
  const detailTitle = document.querySelector('h1[data-en]');
  function setLanguage(language) {
    const en = language === 'en';
    document.documentElement.lang = language;
    elements.forEach((el,i) => {const {node,text}=originals[i]; if(node) node.textContent=en?el.dataset.en:text;});
    images.forEach((el,i) => {el.alt = en ? el.dataset.altEn : alts[i]});
    languages.forEach(el => el.setAttribute('aria-pressed',String(el.dataset.lang===language)));
    document.title = detailTitle ? (en ? detailTitle.dataset.en + ' | Shenghua Wang' : originalTitle) : (en ? 'Shenghua Wang | Films, Prison Art & Journeys' : originalTitle);
    try {localStorage.setItem('wang-language',language)} catch (_) {}
  }
  languages.forEach(btn => btn.addEventListener('click',()=>setLanguage(btn.dataset.lang)));
  try {if(localStorage.getItem('wang-language')==='en') setLanguage('en')} catch (_) {}
  // Mark the current homepage section without changing the URL or scroll position.
  const header = document.querySelector('.masthead');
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

  // Fetch the two original PDF parts on demand and report received bytes.
  const pdfButtons=[...document.querySelectorAll('[data-pdf]')];
  const pdfSize=31498998;
  let pdfPromise, controller;
  async function fetchPart(n, signal, report) {
    const response=await fetch('assets/prison-art-09-part'+n+'.bin',{signal});
    if(!response.ok) throw Error('PDF fetch failed');
    if(!response.body){const part=await response.arrayBuffer();report(part.byteLength);return new Blob([part]);}
    const reader=response.body.getReader(), chunks=[];
    while(true) {
      const {value,done}=await reader.read();
      if(done) break;
      chunks.push(value);
      report(value.byteLength);
    }
    return new Blob(chunks);
  }
  function loadPdf(onProgress){
    if(!pdfPromise){
      controller=new AbortController();
      let received=0;
      const report=bytes=>{received+=bytes;onProgress(Math.min(100,Math.floor(received/pdfSize*100)))};
      pdfPromise=Promise.all([1,2].map(n=>fetchPart(n,controller.signal,report))).then(parts=>{
        const file=new Blob(parts,{type:'application/pdf'});
        if(file.size!==pdfSize)throw Error('PDF length mismatch');
        return URL.createObjectURL(file);
      }).catch(err=>{controller.abort();pdfPromise=null;throw err});
    }
    return pdfPromise;
  }
  pdfButtons.forEach(btn=>btn.addEventListener('click',async()=>{
    const en=()=>document.documentElement.lang==='en';
    const read=btn.dataset.pdf==='read';
    const win=read?window.open('about:blank','_blank'):null;
    let status=btn.parentElement.querySelector('.pdf-status');
    if(!status){status=document.createElement('span');status.className='pdf-status';status.setAttribute('role','status');btn.parentElement.append(status)}
    const progress=document.createElement('progress');
    progress.max=100;progress.value=0;
    progress.setAttribute('aria-label','PDF 下载进度 / PDF download progress');
    const label=document.createElement('span');
    status.replaceChildren(label,progress);
    let last=-1;
    const update=percent=>{
      if(percent===last)return;
      last=percent;progress.value=percent;
      label.textContent=en()?'Loading original PDF (31.5 MB) · '+percent+'%':'正在加载原始 PDF（31.5 MB）· '+percent+'%';
    };
    update(0);
    pdfButtons.forEach(b=>b.disabled=true);
    try{
      const url=await loadPdf(update);
      if(win&&!win.closed){win.location.replace(url);status.textContent='';}
      else{const a=document.createElement('a');a.href=url;a.download='狱望Ⅸ.pdf';document.body.appendChild(a);a.click();a.remove();status.textContent=en()?'PDF ready.':'PDF 已准备好。';}
    }catch(err){
      if(win&&!win.closed)win.close();
      status.textContent=en()?'Unable to load PDF. Please try again.':'PDF 加载失败，请重试。';
    }finally{pdfButtons.forEach(b=>b.disabled=false)}
  }));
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

