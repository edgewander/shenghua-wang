(() => {
  const elements = [...document.querySelectorAll('[data-en]')];
  const originals = elements.map(el => el.innerHTML);
  const images = [...document.querySelectorAll('[data-alt-en]')];
  const alts = images.map(el => el.alt);
  const languages = [...document.querySelectorAll('[data-lang]')];
  const originalTitle = document.title;
  const detailTitle = document.querySelector('h1[data-en]');
  function setLanguage(language) {
    const en = language === 'en';
    document.documentElement.lang = language;
    elements.forEach((el,i) => {if(en) el.textContent = el.dataset.en; else el.innerHTML = originals[i];});
    images.forEach((el,i) => {el.alt = en ? el.dataset.altEn : alts[i]});
    languages.forEach(el => el.setAttribute('aria-pressed',String(el.dataset.lang===language)));
    document.title = detailTitle ? (en ? detailTitle.dataset.en + ' | Shenghua Wang' : originalTitle) : (en ? 'Shenghua Wang | Films, Prison Art & Journeys' : originalTitle);
    try {localStorage.setItem('wang-language',language)} catch (_) {}
  }
  languages.forEach(btn => btn.addEventListener('click',()=>setLanguage(btn.dataset.lang)));
  try {if(localStorage.getItem('wang-language')==='en') setLanguage('en')} catch (_) {}
  document.querySelectorAll('.film-image img').forEach(img=>{
    const fail=()=>img.classList.add('failed');
    img.addEventListener('error',fail);
    if(img.complete&&!img.naturalWidth) fail();
  });
  // The host has a per-file size limit; reconstruct the exact original PDF only on demand.
  const pdfButtons=[...document.querySelectorAll('[data-pdf]')];
  let pdfPromise;
  function loadPdf(){
    if(!pdfPromise)pdfPromise=Promise.all([1,2].map(n=>fetch('assets/prison-art-09-part'+n+'.bin').then(r=>{if(!r.ok)throw Error('PDF fetch failed');return r.arrayBuffer()}))).then(parts=>{
      const size=parts.reduce((sum,p)=>sum+p.byteLength,0);
      if(size!==31498998)throw Error('PDF length mismatch');
      return URL.createObjectURL(new Blob(parts,{type:'application/pdf'}));
    }).catch(err=>{pdfPromise=null;throw err});
    return pdfPromise;
  }
  pdfButtons.forEach(btn=>btn.addEventListener('click',async()=>{
    const en=document.documentElement.lang==='en';
    const read=btn.dataset.pdf==='read';
    const win=read?window.open('about:blank','_blank'):null;
    let status=btn.parentElement.querySelector('.pdf-status');
    if(!status){status=document.createElement('span');status.className='pdf-status';status.setAttribute('role','status');btn.parentElement.append(status)}
    status.textContent=en?'Loading original PDF (31.5 MB)…':'正在加载原始 PDF（31.5 MB）…';
    pdfButtons.forEach(b=>b.disabled=true);
    try{
      const url=await loadPdf();
      if(win&&!win.closed){win.location.replace(url);status.textContent='';}
      else{const a=document.createElement('a');a.href=url;a.download='狱望Ⅸ.pdf';document.body.appendChild(a);a.click();a.remove();status.textContent=en?'PDF ready.':'PDF 已准备好。';}
    }catch(err){
      if(win&&!win.closed)win.close();
      status.textContent=en?'Unable to load PDF. Please try again.':'PDF 加载失败，请重试。';
    }finally{pdfButtons.forEach(b=>b.disabled=false)}
  }));
  const box=document.querySelector('#lightbox');
  if (!box) return;
  const boxImage=box.querySelector('img');
  const caption=box.querySelector('p');
  const nav=box.querySelector('.lightbox-nav');
  const prev=box.querySelector('.prev'), next=box.querySelector('.next'), counter=box.querySelector('.lightbox-counter');
  const zooms=[...document.querySelectorAll('.zoom')];
  let gallery=[], index=0, startX=null;
  function show(i) {
    if(i<0||i>=gallery.length)return;
    index=i;
    const btn=gallery[i];
    boxImage.src=btn.dataset.image;
    boxImage.alt=btn.dataset.caption;
    caption.textContent=btn.dataset.caption;
    if(nav){nav.hidden=gallery.length<2;prev.disabled=i===0;next.disabled=i===gallery.length-1;counter.textContent=(i+1)+' / '+gallery.length}
  }
  zooms.forEach(btn=>btn.addEventListener('click',()=>{
    gallery=btn.dataset.gallery?zooms.filter(b=>b.dataset.gallery===btn.dataset.gallery):[btn];
    show(gallery.indexOf(btn));
    box.showModal();
  }));
  box.querySelector('.close').addEventListener('click',()=>box.close());
  box.addEventListener('click',evt=>{if(evt.target===box)box.close()});
  prev?.addEventListener('click',()=>show(index-1));
  next?.addEventListener('click',()=>show(index+1));
  box.addEventListener('keydown',evt=>{if(evt.key==='ArrowRight')show(index+1);if(evt.key==='ArrowLeft')show(index-1)});
  boxImage.addEventListener('touchstart',evt=>{startX=evt.touches[0].clientX},{passive:true});
  boxImage.addEventListener('touchend',evt=>{if(startX!==null){const dx=evt.changedTouches[0].clientX-startX;if(Math.abs(dx)>50)show(index+(dx<0?1:-1));startX=null;}},{passive:true});
})();
