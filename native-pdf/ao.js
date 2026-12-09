/* Native PDF.js viewer extension. No images or PDF contents are rewritten. */
(() => {
  'use strict';
  const defaults={brightness:100,contrast:100,sharpness:0,saturation:100,warmth:0};
  const definitions=[
    ['brightness','Яскравість',75,125,5],
    ['contrast','Контрастність',80,150,5],
    ['sharpness','Різкість',0,40,5],
    ['saturation','Насиченість',0,150,5],
    ['warmth','Теплий відтінок',0,35,5]
  ];
  const presets={original:{...defaults},text:{...defaults,contrast:115,sharpness:20},warm:{...defaults,brightness:95,warmth:25},mono:{...defaults,saturation:0}};
  const storageKey='ao-native-display-v1',markKey='ao-native-bookmarks-v1';
  function read(k,fallback){try{return JSON.parse(localStorage.getItem(k))??fallback}catch{return fallback}}
  function save(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch{}}
  let values={...defaults};
  const saved=read(storageKey,{});
  for(const [name,,min,max] of definitions)if(typeof saved[name]==='number'&&Number.isFinite(saved[name]))values[name]=Math.min(max,Math.max(min,saved[name]));
  const raw=read(markKey,[]);
  let marks=Array.isArray(raw)?raw.filter(x=>Number.isInteger(x)&&x>=1&&x<=1062):[];
  const $=id=>document.getElementById(id);
  function initialize(){
    if($('aoSettingsButton'))return;
    const toolbar=$('toolbarViewerRight');
    if(!toolbar)return;
    const opener=document.createElement('button');opener.id='aoSettingsButton';opener.type='button';opener.title='Налаштування читання';opener.setAttribute('aria-label',opener.title);opener.setAttribute('aria-haspopup','dialog');
    opener.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h4m4 0h8M4 12h10m4 0h2M4 18h2m4 0h10"/><circle cx="10" cy="6" r="2"/><circle cx="16" cy="12" r="2"/><circle cx="8" cy="18" r="2"/></svg>';
    toolbar.prepend(opener);
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('width','0');svg.setAttribute('height','0');svg.style.position='absolute';svg.setAttribute('aria-hidden','true');svg.innerHTML='<defs><filter id="aoNativeSharpen" x="0%" y="0%" width="100%" height="100%" color-interpolation-filters="sRGB"><feConvolveMatrix id="aoNativeKernel" order="3" divisor="1" edgeMode="duplicate" preserveAlpha="true" kernelMatrix="0 0 0 0 1 0 0 0 0"/></filter></defs>';document.body.append(svg);
    const dialog=document.createElement('dialog');dialog.id='aoSettings';dialog.setAttribute('aria-labelledby','aoSettingsTitle');
    dialog.innerHTML='<div class="ao-head"><strong id="aoSettingsTitle">Налаштування читання</strong><button id="aoClose" type="button" aria-label="Закрити">✕</button></div><div class="ao-presets"><button data-preset="original">Оригінал</button><button data-preset="text">Текст</button><button data-preset="warm">Теплий</button><button data-preset="mono">Ч/Б</button></div>'+
      definitions.map(([n,label,min,max,step])=>'<div class="ao-label"><label for="ao-'+n+'">'+label+'</label><output id="ao-value-'+n+'"></output></div><input id="ao-'+n+'" type="range" min="'+min+'" max="'+max+'" step="'+step+'">').join('')+
      '<div class="ao-actions"><button id="aoReset">Відновити оригінал</button><button id="aoMark">Закладка</button></div><h3>Мої закладки</h3><div id="aoBookmarks"></div><p class="ao-note">Фільтри змінюють тільки відображення. Для рентгенограм та клінічних ілюстрацій використовуйте оригінал.</p>';
    document.body.append(dialog);
    const app=()=>window.PDFViewerApplication;
    function apply(persist=false){
      const f=[],a=values.sharpness/100;
      $('aoNativeKernel').setAttribute('kernelMatrix',[0,-a,0,-a,1+4*a,-a,0,-a,0].join(' '));
      if(a)f.push('url("#aoNativeSharpen")');
      if(values.brightness!==100)f.push('brightness('+values.brightness+'%)');
      if(values.contrast!==100)f.push('contrast('+values.contrast+'%)');
      if(values.saturation!==100)f.push('saturate('+values.saturation+'%)');
      if(values.warmth)f.push('sepia('+values.warmth+'%)');
      document.documentElement.style.setProperty('--ao-page-filter',f.join(' ')||'none');
      for(const [n] of definitions){$('ao-'+n).value=values[n];$('ao-value-'+n).textContent=values[n]+'%'}
      for(const b of dialog.querySelectorAll('[data-preset]'))b.setAttribute('aria-pressed',String(definitions.every(([n])=>values[n]===presets[b.dataset.preset][n])));
      if(persist)save(storageKey,values);
    }
    function renderMarks(){
      const list=$('aoBookmarks');list.replaceChildren();
      const page=app()?.page;
      $('aoMark').textContent=marks.includes(page)?'Видалити закладку':'Додати закладку';
      $('aoMark').disabled=!app()?.pdfDocument;
      for(const n of [...new Set(marks)].sort((a,b)=>a-b)){
        const row=document.createElement('div');row.className='ao-mark-row';
        const go=document.createElement('button');go.textContent='Сторінка '+n;go.onclick=()=>{if(app()?.pdfDocument){dialog.close();app().page=n}};
        const del=document.createElement('button');del.textContent='✕';del.setAttribute('aria-label','Видалити закладку '+n);del.onclick=()=>{marks=marks.filter(x=>x!==n);save(markKey,marks);renderMarks()};row.append(go,del);list.append(row);
      }
      if(!marks.length)list.textContent='Закладок поки немає.';
    }
    for(const [n] of definitions)$('ao-'+n).addEventListener('input',e=>{values[n]=Number(e.target.value);apply(true)});
    for(const b of dialog.querySelectorAll('[data-preset]'))b.onclick=()=>{values={...presets[b.dataset.preset]};apply(true)};
    $('aoReset').onclick=()=>{values={...defaults};apply(true)};
    $('aoMark').onclick=()=>{const n=app()?.page;if(!Number.isInteger(n))return;marks=marks.includes(n)?marks.filter(x=>x!==n):[...marks,n];save(markKey,marks);renderMarks()};
    opener.onclick=()=>{renderMarks();dialog.showModal()};
    $('aoClose').onclick=()=>dialog.close();
    dialog.addEventListener('close',()=>opener.focus({preventScroll:true}));
    apply();
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',initialize,{once:true});else initialize();
})();