'use strict';
// Enhancement layer; reader.js retains all manifest, links, search and storage behavior.
const uiProgress=$('progress'),hint=$('pageHint');let jumps=[],scrubbing=false;
const coreControls=controls;controls=function(){coreControls();$('quickSearch').disabled=!m;uiProgress.disabled=!m;if(!m)return;uiProgress.max=m.pages.length;if(!scrubbing)uiProgress.value=n;uiProgress.setAttribute('aria-valuetext','Сторінка '+n+' із '+m.pages.length);$('backJump').disabled=!jumps.length};
fit=function(){if(!m)return;const p=m.pages[n-1],c=getComputedStyle(view),w=Math.max(80,view.clientWidth-parseFloat(c.paddingLeft)-parseFloat(c.paddingRight)),h=Math.max(80,view.clientHeight-parseFloat(c.paddingTop)-parseFloat(c.paddingBottom));const base=fitMode==='height'?Math.min(w,h*p.width/p.height):Math.min(w,p.width);img.style.width=Math.round(base*zoom)+'px';img.style.aspectRatio=p.width+' / '+p.height};
function zoomAt(value,x=view.clientWidth/2,y=view.clientHeight/2){if(!m||paper.hidden)return;const before=img.getBoundingClientRect(),v=view.getBoundingClientRect();const fx=(v.left+x-before.left)/before.width,fy=(v.top+y-before.top)/before.height;zoom=Math.max(.75,Math.min(5,value));fit();const after=img.getBoundingClientRect();view.scrollLeft+=after.left+fx*after.width-v.left-x;view.scrollTop+=after.top+fy*after.height-v.top-y}
$('plus').onclick=()=>zoomAt(zoom*1.25);$('minus').onclick=()=>zoomAt(zoom/1.25);
$('fit').onclick=()=>{zoom=1;fitMode=fitMode==='width'?'height':'width';fit();view.scrollTo(0,0);$('fit').title=fitMode==='width'?'Вписати за висотою':'Вписати за шириною';$('fit').setAttribute('aria-pressed',String(fitMode==='height'))};
$('quickSearch').onclick=()=>{panel.showModal();setTab('search');$('search').focus()};
uiProgress.oninput=()=>{scrubbing=true;hint.hidden=false;hint.textContent='Сторінка '+uiProgress.value+' / '+m.pages.length};
uiProgress.onchange=()=>{scrubbing=false;hint.hidden=true;show(Number(uiProgress.value))};
uiProgress.onblur=()=>{if(scrubbing){scrubbing=false;hint.hidden=true;uiProgress.value=n}};
$('page').addEventListener('focus',()=> $('page').select());
function reading(on){document.body.classList.toggle('reading',on);$('exitRead').hidden=!on;requestAnimationFrame(fit)}
$('full').onclick=()=>reading(true);$('exitRead').onclick=()=>reading(false);
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!panel.open&&document.body.classList.contains('reading'))reading(false)});
view.addEventListener('dblclick',e=>{if(e.target.closest('a')||paper.hidden)return;const v=view.getBoundingClientRect();zoomAt(zoom>1?1:2,e.clientX-v.left,e.clientY-v.top)});
let lastTap=null;view.addEventListener('touchend',e=>{if(e.changedTouches.length!==1||e.target.closest('a')){lastTap=null;return}const p=e.changedTouches[0],now=performance.now();if(lastTap&&now-lastTap.t<300&&Math.hypot(p.clientX-lastTap.x,p.clientY-lastTap.y)<25){lastTap=null;const v=view.getBoundingClientRect();zoomAt(zoom>1?1:2,p.clientX-v.left,p.clientY-v.top)}else lastTap={t:now,x:p.clientX,y:p.clientY}},{passive:true});
view.addEventListener('click',e=>{const a=e.target.closest('#links a[href^="#p="]');if(a){jumps.push(n);if(jumps.length>50)jumps.shift()}},true);
$('backJump').onclick=()=>{if(jumps.length){const p=jumps.pop();panel.close();show(p)}};
const baseSetTab=setTab;setTab=function(t){baseSetTab(t);$('entries').scrollTop=0;$('backJump').disabled=!jumps.length};
const baseTheme=$('theme').onclick;$('theme').onclick=()=>{baseTheme();document.querySelector('meta[name=theme-color]').content=document.body.classList.contains('dark')?'#20262e':'#f9fafb'};
document.querySelector('meta[name=theme-color]').content=document.body.classList.contains('dark')?'#20262e':'#f9fafb';
controls();window.addEventListener('resize',()=>requestAnimationFrame(fit));

/* Reading-only presentation: suppress native image actions without blocking navigation. */
{
  const guardStyle=document.createElement('style');
  guardStyle.textContent=`
    #viewport,#paper,#sheet,#pageSurface,#entries{
      -webkit-touch-callout:none;-webkit-user-select:none;user-select:none;
      -webkit-user-drag:none;
    }
    #sheet{pointer-events:none}
    #paper.surface-ready #sheet{opacity:0}
    #pageSurface{position:absolute;inset:0;width:100%;height:100%;z-index:1;
      display:block;pointer-events:auto;touch-action:inherit;background:#fff;
      box-shadow:0 1px 12px #0002}
    #links{z-index:2}
    #search,#page{-webkit-user-select:text;user-select:text;-webkit-touch-callout:default}
  `;
  document.head.append(guardStyle);
  const surface=document.createElement('canvas');
  surface.id='pageSurface';
  surface.hidden=true;
  surface.setAttribute('aria-hidden','true');
  surface.setAttribute('draggable','false');
  paper.insertBefore(surface,$('links'));
  function clearSurface(){
    paper.classList.remove('surface-ready');
    surface.hidden=true;
  }
  function paintSurface(){
    if(!img.complete||!img.naturalWidth||!img.naturalHeight)return;
    try{
      surface.width=img.naturalWidth;
      surface.height=img.naturalHeight;
      const ctx=surface.getContext('2d',{alpha:false});
      if(!ctx)throw Error('canvas');
      ctx.drawImage(img,0,0);
      surface.hidden=false;
      paper.classList.add('surface-ready');
    }catch{clearSurface()}
  }
  // The original image remains as the layout/accessibility element; the visible surface is a canvas.
  img.addEventListener('load',paintSurface);
  img.addEventListener('error',clearSurface);
  new MutationObserver(()=>{clearSurface();if(img.complete)paintSurface()})
    .observe(img,{attributes:true,attributeFilter:['src']});
  if(img.complete)paintSurface();
  const editable=t=>t instanceof Element&&!!t.closest('input,textarea,[contenteditable="true"]');
  const suppress=e=>{if(!editable(e.target))e.preventDefault()};
  for(const type of ['contextmenu','dragstart','selectstart','copy','cut']){
    document.addEventListener(type,suppress,{capture:true});
  }
  document.addEventListener('keydown',e=>{
    if(!(e.ctrlKey||e.metaKey))return;
    const k=e.key.toLowerCase();
    if(k==='s'||k==='p'||(!editable(e.target)&&['c','x','a'].includes(k)))e.preventDefault();
  },true);
}
